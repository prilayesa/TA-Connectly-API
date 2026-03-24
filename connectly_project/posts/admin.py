from django.contrib import admin

from .models import Post, Comment, Like, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role")
    list_filter = ("role",)
    search_fields = ("user__username", "user__email")


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "author", "privacy", "post_type", "created_at")
    list_filter = ("privacy", "post_type")


admin.site.register(Comment)
admin.site.register(Like)
