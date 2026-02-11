from django.db import models

# Create your models here.


class Conversation(models.Model):

    agentAi = models.ForeignKey('aiAgent.AgentAi', on_delete=models.CASCADE, related_name='conversations')
    contact_id = models.CharField(max_length=100)
    contact_name = models.CharField(max_length=120, blank=True, null=True)

    status = models.CharField(default='open', max_length=20)

    last_message_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)


    class Meta:
        unique_together = ['agentAi', 'contact_id']
        indexes = [
            models.Index(fields=['agentAi', 'contact_id']),
        ]

    
class Message(models.Model):
    ROLE_CHOICES = [
        ('user', 'User'),
        ('assistant', 'AI'),
        ('system', 'System')
    ]

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')

    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()

    tokens_used = models.IntegerField(default=0)

    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sent_at']

