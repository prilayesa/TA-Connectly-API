"""Create UserProfile for new users; bump feed cache when feed-related data changes."""
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from .models import UserProfile, Post, Comment, Like
from .cache_utils import bump_feed_cache_version

User = get_user_model()


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.get_or_create(user=instance)


@receiver(post_save, sender=Post)
@receiver(post_delete, sender=Post)
@receiver(post_save, sender=Comment)
@receiver(post_delete, sender=Comment)
@receiver(post_save, sender=Like)
@receiver(post_delete, sender=Like)
def invalidate_feed_cache_signal(**kwargs):
    bump_feed_cache_version()
