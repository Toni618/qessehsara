from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Story


@receiver(post_delete, sender=Story)
def delete_story_files(sender, instance, **kwargs):
    for field in (instance.audio, instance.song_audio):
        if field and field.name:
            try:
                field.delete(save=False)
            except OSError:
                pass
