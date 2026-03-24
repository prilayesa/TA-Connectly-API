from django.db import models
from django.conf import settings
from django.contrib.auth.models import User


class UserProfile(models.Model):
    """RBAC: admin / user / guest (guest is reserved; unauthenticated callers behave as guest without a row)."""

    ROLE_ADMIN = "admin"
    ROLE_USER = "user"
    ROLE_GUEST = "guest"
    ROLE_CHOICES = [
        (ROLE_ADMIN, "Admin"),
        (ROLE_USER, "User"),
        (ROLE_GUEST, "Guest"),
    ]

    user = models.OneToOneField(User, related_name="profile", on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_USER)

    def __str__(self):
        return f"{self.user.username} ({self.role})"


class Post(models.Model):
    POST_TYPES = [
        ("text", "Text"),
        ("image", "Image"),
        ("video", "Video"),
    ]

    PRIVACY_PUBLIC = "public"
    PRIVACY_PRIVATE = "private"
    PRIVACY_CHOICES = [
        (PRIVACY_PUBLIC, "Public"),
        (PRIVACY_PRIVATE, "Private"),
    ]

    title = models.CharField(max_length=255, default="Untitled")
    content = models.TextField()
    author = models.ForeignKey(User, related_name="posts", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    post_type = models.CharField(max_length=10, choices=POST_TYPES, default="text")
    metadata = models.JSONField(default=dict, blank=True)
    privacy = models.CharField(
        max_length=10, choices=PRIVACY_CHOICES, default=PRIVACY_PUBLIC
    )

    def __str__(self):
        return f"{self.title} by {self.author.username}"


class Comment(models.Model):
    text = models.TextField()
    author = models.ForeignKey(User, related_name="comments", on_delete=models.CASCADE)
    post = models.ForeignKey(Post, related_name="comments", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.author.username} on Post {self.post.id}"


class Like(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name="likes",
        on_delete=models.CASCADE,
    )
    post = models.ForeignKey(
        Post,
        related_name="likes",
        on_delete=models.CASCADE,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "post")

    def __str__(self):
        return f"{self.user.username} liked post {self.post.id}"
