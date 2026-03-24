from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Post, Comment, Like, UserProfile


class UserSerializer(serializers.ModelSerializer):
    """User fields for API responses; role comes from UserProfile. Password only on create."""

    role = serializers.SerializerMethodField()
    password = serializers.CharField(write_only=True, required=True, min_length=1)
    id = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "role"]

    def get_role(self, obj):
        profile = getattr(obj, "profile", None)
        return profile.role if profile else UserProfile.ROLE_USER

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email") or "",
            password=password,
        )


class PostSerializer(serializers.ModelSerializer):
    """Post CRUD; author is set by the view on create."""

    author = UserSerializer(read_only=True)
    comments = serializers.StringRelatedField(many=True, read_only=True)
    likes_count = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            "id",
            "title",
            "content",
            "author",
            "created_at",
            "post_type",
            "metadata",
            "privacy",
            "comments",
            "likes_count",
        ]
        read_only_fields = ["id", "author", "created_at", "comments", "likes_count"]

    def get_likes_count(self, obj):
        return obj.likes.count()


class LikeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Like
        fields = ["id", "user", "post", "created_at"]


class CommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ["id", "text", "author", "post", "created_at"]

    def validate_post(self, value):
        if not Post.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Post not found.")
        return value

    def validate_author(self, value):
        if not User.objects.filter(id=value.id).exists():
            raise serializers.ValidationError("Author not found.")
        return value


class FeedSerializer(serializers.ModelSerializer):
    """
    News feed rows: nested author, counts, privacy, and user_liked for the request user.
    """

    author = UserSerializer(read_only=True)
    likes_count = serializers.IntegerField(read_only=True)
    comments_count = serializers.IntegerField(read_only=True)
    user_liked = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            "id",
            "title",
            "content",
            "author",
            "created_at",
            "post_type",
            "privacy",
            "likes_count",
            "comments_count",
            "user_liked",
        ]

    def get_user_liked(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            return obj.likes.filter(user=request.user).exists()
        return False
