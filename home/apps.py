from django.apps import AppConfig


class HomeConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'home'

    def ready(self):
        from . import schema
from star_ratings.apps import StarRatingsAppConfig


class LegacyStarRatingsConfig(StarRatingsAppConfig):
    default_auto_field = "django.db.models.AutoField"
