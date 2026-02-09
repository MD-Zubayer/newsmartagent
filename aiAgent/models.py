from django.db import models
from django.conf import settings
from django.utils import timezone
from django_cryptography.fields import encrypt



# Create your models here.


class AgentAI(models.Model):

    PLATFORM_CHOICES = [
        ('whatsapp', 'WhatsApp'),
        ('messanger', 'Messanger'),
    ]
    CATEGORY_CHOICE = (
        ('business', 'Business (Sales/Orders)'),
        ('creator', 'Content Creator (Audience)'),
        ('personal', 'Personal Assistant'),
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='agentsAi')

    name = models.CharField(max_length=120, null=True, blank=True)
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES)
    ai_agent_type = models.CharField(max_length=20, choices=CATEGORY_CHOICE, default='business')

    page_id = models.CharField(max_length=100, unique=True, db_index=True, blank=True)

    access_token = encrypt(models.TextField())
    webhook_secret = models.CharField(max_length=255, blank=True)

    system_prompt = models.TextField()
    greeting_message = models.TextField(blank=True, null=True)

    custom_keywords = models.TextField(
        default="দাম, স্টক, ঠিকানা, price, info", 
        help_text="কমা দিয়ে কি-ওয়ার্ডগুলো লিখুন"
    )
    ai_model = models.CharField(max_length=50,default="gpt-4o-mini")
    temperature = models.FloatField(default=0.7)
    max_tokens = models.IntegerField(default=200)

    token_expires_at = models.DateTimeField(null=True, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    

    def is_token_valid(self):
        if not self.token_expires_at:
            return True
        return self.token_expires_at > timezone.now()
    
    def __str__(self):
        return f'{self.name} ({self.user})'



class UserMemory(models.Model):
    ai_agent = models.ForeignKey(AgentAI, on_delete=models.CASCADE)
    sender_id = models.CharField(max_length=255)
    data = models.JSONField(default=dict)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('ai_agent', 'sender_id')

class MissingRequirement(models.Model):
    ai_agent = models.ForeignKey(AgentAI, on_delete=models.CASCADE)
    sender_id = models.CharField(max_length=255)
    question = models.TextField()
    checked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.question[:30]} - {self.sender_id}"
