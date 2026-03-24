import json
from urllib.parse import urlencode

from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth import login
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.cache import cache
from rest_framework.authentication import TokenAuthentication
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from rest_framework.authtoken.models import Token
from django.db.models import Count, Q
from django.utils.dateparse import parse_date

from singletons.logger_singleton import LoggerSingleton
from factories.post_factory import PostFactory
from .models import Post, Comment, Like
from .permissions import IsAdmin, IsPostAuthorOrAdmin
from .privacy_utils import can_view_post, posts_visible_queryset
from .cache_utils import build_feed_cache_key, FEED_CACHE_TTL
from .serializers import (
    UserSerializer,
    PostSerializer,
    CommentSerializer,
    FeedSerializer,
)

User = get_user_model()


# --- Legacy JSON helpers (kept for compatibility) ---


def get_users(request):
    try:
        users = list(User.objects.values("id", "username", "email", "date_joined"))
        return JsonResponse(users, safe=False)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
def create_user(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            user = User.objects.create_user(
                username=data["username"],
                email=data["email"],
                password=data["password"],
            )
            return JsonResponse(
                {"id": user.id, "message": "User created successfully"}, status=201
            )
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)


def get_posts(request):
    try:
        posts = list(Post.objects.values("id", "content", "author", "created_at"))
        return JsonResponse(posts, safe=False)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
def create_post(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            author = User.objects.get(id=data["author"])
            post = Post.objects.create(content=data["content"], author=author)
            return JsonResponse(
                {"id": post.id, "message": "Post created successfully"}, status=201
            )
        except User.DoesNotExist:
            return JsonResponse({"error": "Author not found"}, status=404)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)


def _user_role_payload(user):
    profile = getattr(user, "profile", None)
    role = profile.role if profile else "user"
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": role,
    }


@csrf_exempt
def verify_password(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            username = data.get("username")
            password = data.get("password")
            user = authenticate(username=username, password=password)

            if user is not None:
                login(request, user)
                token, _ = Token.objects.get_or_create(user=user)
                payload = _user_role_payload(user)
                payload["token"] = token.key
                payload["message"] = "Authentication successful!"
                return JsonResponse(payload)
            return JsonResponse({"error": "Invalid credentials."}, status=401)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)


class UserListCreate(APIView):
    def get(self, request):
        users = User.objects.all()
        serializer = UserSerializer(users, many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PostListCreate(APIView):
    """GET: posts visible to caller. POST: authenticated users create posts."""

    authentication_classes = [TokenAuthentication]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated()]
        return [AllowAny()]

    def get(self, request):
        logger = LoggerSingleton().get_logger()
        logger.info("User requested the list of posts!")
        qs = Post.objects.all().order_by("-created_at")
        qs = posts_visible_queryset(request, qs)
        serializer = PostSerializer(qs, many=True)
        return Response(serializer.data)

    def post(self, request):
        try:
            privacy = request.data.get("privacy", Post.PRIVACY_PUBLIC)
            new_post = PostFactory.create_post(
                post_type=request.data.get("post_type"),
                title=request.data.get("title"),
                author=request.user,
                content=request.data.get("content"),
                metadata=request.data.get("metadata"),
                privacy=privacy,
            )
            return Response(
                PostSerializer(new_post).data, status=status.HTTP_201_CREATED
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class CommentListCreate(APIView):
    def get(self, request):
        comments = Comment.objects.all()
        serializer = CommentSerializer(comments, many=True)
        return Response(serializer.data)


def _feed_pagination_url(request, page_num):
    params = request.query_params.copy()
    params["page"] = str(page_num)
    return request.build_absolute_uri(request.path + "?" + params.urlencode())


def _feed_validate_query_params(request):
    """Return (error_response_or_none, sort_by_str)."""
    sort_by = request.query_params.get("sort_by", "created_at")
    if sort_by not in ("created_at", "likes_count"):
        return (
            Response(
                {"error": 'sort_by must be "created_at" or "likes_count"'},
                status=status.HTTP_400_BAD_REQUEST,
            ),
            None,
        )

    post_type = request.query_params.get("post_type")
    if post_type:
        valid_types = ["text", "image", "video"]
        for pt in [t.strip() for t in post_type.split(",")]:
            if pt not in valid_types:
                return (
                    Response(
                        {
                            "error": f'post_type must be one of: {", ".join(valid_types)}',
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    ),
                    None,
                )

    author_id = request.query_params.get("author_id")
    if author_id:
        try:
            int(author_id)
        except ValueError:
            return (
                Response(
                    {"error": "author_id must be an integer"},
                    status=status.HTTP_400_BAD_REQUEST,
                ),
                None,
            )

    date_from = request.query_params.get("date_from")
    if date_from and parse_date(date_from) is None:
        return (
            Response(
                {"error": "date_from must be in YYYY-MM-DD format"},
                status=status.HTTP_400_BAD_REQUEST,
            ),
            None,
        )

    date_to = request.query_params.get("date_to")
    if date_to and parse_date(date_to) is None:
        return (
            Response(
                {"error": "date_to must be in YYYY-MM-DD format"},
                status=status.HTTP_400_BAD_REQUEST,
            ),
            None,
        )

    return (None, sort_by)


class FeedView(APIView):
    """
    GET /feed/ — paginated feed with filters; results cached per user + query string.
    """

    def get(self, request):
        try:
            page = int(request.query_params.get("page", 1))
            page_size = int(request.query_params.get("page_size", 10))

            if page < 1:
                return Response(
                    {"error": "page must be a positive integer"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if page_size < 1 or page_size > 50:
                return Response(
                    {"error": "page_size must be between 1 and 50"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            err, sort_by = _feed_validate_query_params(request)
            if err:
                return err

            cache_key = build_feed_cache_key(request)
            cached = cache.get(cache_key)
            if cached is not None:
                return Response(cached)

            queryset = Post.objects.annotate(
                likes_count=Count("likes"),
                comments_count=Count("comments"),
            ).select_related("author").prefetch_related("likes")

            queryset = posts_visible_queryset(request, queryset)

            post_type = request.query_params.get("post_type")
            if post_type:
                post_types = [t.strip() for t in post_type.split(",")]
                queryset = queryset.filter(post_type__in=post_types)

            author_id = request.query_params.get("author_id")
            if author_id:
                queryset = queryset.filter(author_id=int(author_id))

            search = request.query_params.get("search")
            if search:
                queryset = queryset.filter(
                    Q(title__icontains=search) | Q(content__icontains=search)
                )

            date_from = request.query_params.get("date_from")
            if date_from:
                from_date = parse_date(date_from)
                queryset = queryset.filter(created_at__date__gte=from_date)

            date_to = request.query_params.get("date_to")
            if date_to:
                to_date = parse_date(date_to)
                queryset = queryset.filter(created_at__date__lte=to_date)

            if sort_by == "created_at":
                queryset = queryset.order_by("-created_at")
            else:
                queryset = queryset.order_by("-likes_count", "-created_at")

            total_count = queryset.count()
            start = (page - 1) * page_size
            end = start + page_size
            total_pages = (total_count + page_size - 1) // page_size if total_count else 0
            paginated_posts = queryset[start:end]

            serializer = FeedSerializer(
                paginated_posts, many=True, context={"request": request}
            )

            next_page = None
            prev_page = None
            if page < total_pages:
                next_page = _feed_pagination_url(request, page + 1)
            if page > 1:
                prev_page = _feed_pagination_url(request, page - 1)

            response_payload = {
                "count": total_count,
                "next": next_page,
                "previous": prev_page,
                "page": page,
                "page_size": page_size,
                "total_pages": total_pages,
                "results": list(serializer.data),
            }
            cache.set(cache_key, response_payload, FEED_CACHE_TTL)
            return Response(response_payload, status=status.HTTP_200_OK)

        except ValueError as e:
            return Response(
                {"error": f"Invalid parameter: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except Exception as e:
            return Response(
                {"error": f"Feed retrieval failed: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


class PostDetailView(APIView):
    """GET: public or authorized private. PUT: author or admin. DELETE: admin only."""

    authentication_classes = [TokenAuthentication]

    def get_permissions(self):
        if self.request.method == "GET":
            return [AllowAny()]
        if self.request.method == "DELETE":
            return [IsAuthenticated(), IsAdmin()]
        return [IsAuthenticated(), IsPostAuthorOrAdmin()]

    def get(self, request, pk):
        try:
            post = Post.objects.get(pk=pk)
        except Post.DoesNotExist:
            return Response({"error": "Post not found"}, status=status.HTTP_404_NOT_FOUND)
        if not can_view_post(request, post):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = PostSerializer(post, context={"request": request})
        return Response(serializer.data)

    def put(self, request, pk):
        try:
            post = Post.objects.get(pk=pk)
        except Post.DoesNotExist:
            return Response({"error": "Post not found"}, status=status.HTTP_404_NOT_FOUND)
        self.check_object_permissions(request, post)
        serializer = PostSerializer(post, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        try:
            post = Post.objects.get(pk=pk)
        except Post.DoesNotExist:
            return Response({"error": "Post not found"}, status=status.HTTP_404_NOT_FOUND)
        post.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProtectedView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"message": "Authenticated!"})


class CreatePostView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        try:
            post = PostFactory.create_post(
                post_type=data["post_type"],
                title=data["title"],
                author=request.user,
                content=data.get("content", ""),
                metadata=data.get("metadata", {}),
                privacy=data.get("privacy", Post.PRIVACY_PUBLIC),
            )
            return Response(
                {
                    "message": "Post created successfully!",
                    "post_id": post.id,
                },
                status=status.HTTP_201_CREATED,
            )
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class LikePostView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            post = Post.objects.get(pk=pk)
        except Post.DoesNotExist:
            return Response({"error": "Post not found"}, status=status.HTTP_404_NOT_FOUND)
        if not can_view_post(request, post):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        like, created = Like.objects.get_or_create(user=request.user, post=post)
        if created:
            return Response({"message": "Post liked"}, status=status.HTTP_201_CREATED)
        return Response({"message": "Already liked"}, status=status.HTTP_200_OK)


class CommentCreateView(APIView):
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            post = Post.objects.get(pk=pk)
        except Post.DoesNotExist:
            return Response({"error": "Post not found"}, status=status.HTTP_404_NOT_FOUND)
        if not can_view_post(request, post):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        text = request.data.get("text") or request.data.get("content")
        if not text:
            return Response(
                {"error": "No comment text provided"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        comment = Comment.objects.create(post=post, author=request.user, text=text)
        return Response(CommentSerializer(comment).data, status=status.HTTP_201_CREATED)


class PostCommentsView(APIView):
    def get(self, request, pk):
        try:
            post = Post.objects.get(pk=pk)
        except Post.DoesNotExist:
            return Response({"error": "Post not found"}, status=status.HTTP_404_NOT_FOUND)
        if not can_view_post(request, post):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        comments = post.comments.select_related("author").all()
        return Response(CommentSerializer(comments, many=True).data)


class CommentDeleteView(APIView):
    """Admin-only comment removal (RBAC)."""

    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated, IsAdmin]

    def delete(self, request, pk):
        try:
            comment = Comment.objects.get(pk=pk)
        except Comment.DoesNotExist:
            return Response({"error": "Comment not found"}, status=status.HTTP_404_NOT_FOUND)
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
