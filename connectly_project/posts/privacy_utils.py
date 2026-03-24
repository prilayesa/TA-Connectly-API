"""Who may read or interact with a post (public vs private)."""
from .models import Post
from .permissions import user_is_admin


def can_view_post(request, post):
    """Public posts: anyone. Private: author or admin only (404 to others)."""
    if post.privacy == Post.PRIVACY_PUBLIC:
        return True
    if not request.user.is_authenticated:
        return False
    if user_is_admin(request.user):
        return True
    return post.author_id == request.user.id


def posts_visible_queryset(request, queryset):
    """Filter queryset to posts visible in list/feed for this request."""
    if request.user.is_authenticated:
        from django.db.models import Q

        return queryset.filter(
            Q(privacy=Post.PRIVACY_PUBLIC) | Q(author=request.user)
        )
    return queryset.filter(privacy=Post.PRIVACY_PUBLIC)
