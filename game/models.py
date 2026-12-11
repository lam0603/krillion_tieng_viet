from django.db import models

class Topic(models.Model):
    title = models.CharField(max_length=200)
    answers = models.JSONField(default=list)
    def __str__(self):
        return self.title

class Room(models.Model):
    code = models.CharField(max_length=8, unique=True)
    settings = models.JSONField(default=dict)
    state = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
