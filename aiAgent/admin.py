from django.contrib import admin
from .models import AgentAI,MissingRequirement

# Register your models here.


# @admin.register(AgentAI)
# class AgentAIAdmin(admin.ModelAdmin):
#     list_display = (
#         'name',
#         'user',
#         'platform',
#         'page_id',
#         'is_active',
#         'created_at_short',
#         'token_status',
#     )
    
#     list_filter = (
#         'platform',
#         'is_active',
#         'create_at',
#         'user',
#     )
    
#     search_fields = (
#         'name',
#         'page_id',
#         'user__username',
#         'user__email',
#     )
    
#     readonly_fields = (
#         'create_at',
#         'page_id',          # usually shouldn't change after creation
#         'webhook_secret',   # sensitive
#         'access_token',     # encrypted & sensitive
#         'token_expires_at',
#     )
    
#     fieldsets = (
#         ('Basic Info', {
#             'fields': (
#                 'user',
#                 'name',
#                 'platform',
#                 'page_id',
#                 'is_active',
#             )
#         }),
#         ('Credentials', {
#             'fields': (
#                 'access_token',
#                 'webhook_secret',
#                 'token_expires_at',
#             ),
#             'classes': ('collapse',),
#         }),
#         ('AI Settings', {
#             'fields': (
#                 'system_prompt',
#                 'greeting_message',
#                 'ai_model',
#                 'temperature',
#                 'max_tokens',
#             )
#         }),
#         ('Metadata', {
#             'fields': ('create_at',),
#             'classes': ('collapse',),
#         }),
#     )

#     def created_at_short(self, obj):
#         return obj.create_at.strftime('%Y-%m-%d %H:%M')
#     created_at_short.short_description = "Created"
#     created_at_short.admin_order_field = 'create_at'

#     def token_status(self, obj):
#         if obj.is_token_valid():
#             return "✓ Valid"
#         return "✗ Expired / Missing"
#     token_status.short_description = "Token"
#     token_status.admin_order_field = 'token_expires_at'

#     def get_queryset(self, request):
#         qs = super().get_queryset(request)
#         # Optional: show only agents of the current admin user (uncomment if needed)
#         # if not request.user.is_superuser:
#         #     qs = qs.filter(user=request.user)
#         return qs


# # If you want to also allow superusers to see/edit all records easily:
# class AgentAIAdminForSuperuser(AgentAIAdmin):
#     def get_queryset(self, request):
#         return super(AgentAIAdmin, self).get_queryset(request)

#     def get_readonly_fields(self, request, obj=None):
#         if request.user.is_superuser:
#             return []
#         return super().get_readonly_fields(request, obj)


@admin.register(AgentAI)
class AgentAIAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'platform', 'page_id', 'is_active', 'created_short','custom_keywords', 'created_at', 'access_token', 'webhook_secret']
    list_filter = ['platform', 'is_active', 'user']
    search_fields = ['name', 'page_id', 'user__username']
    # readonly_fields = ['create_at', 'access_token', 'webhook_secret']

    def created_short(self, obj):
        return obj.created_at.strftime('%Y-%m-%d %H:%M')
    created_short.short_description = "Created"




@admin.register(MissingRequirement)
class MissingRequirementAdmin(admin.ModelAdmin):
    list_display = [
        'question',
        'sender_id',
        'ai_agent',
        'checked_at',
    ]
    
    list_filter = [
        'ai_agent',
        'checked_at',
    ]
    
    search_fields = [
        'question',
        'sender_id',
        'ai_agent__name',
        'ai_agent__page_id',
    ]
    
    date_hierarchy = 'checked_at'
    
    readonly_fields = ['checked_at']
    
    list_per_page = 25
    
    ordering = ['-checked_at']
    
    fieldsets = (
        ('Relation', {
            'fields': ('ai_agent', 'sender_id'),
        }),
        ('Question', {
            'fields': ('question',),
        }),
        ('Metadata', {
            'fields': ('checked_at',),
            'classes': ('collapse',)
        }),
    )