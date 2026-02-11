from allauth.account.decorators import secure_admin_login
from django.conf import settings
from django.contrib import admin
from django.contrib.auth import admin as auth_admin
from django.utils.translation import gettext_lazy as _

from users.forms import UserAdminChangeForm, UserAdminCreationForm
from .models import User, Profile, Payment, Offer, Subscription, Platform

# Force Django Admin to use allauth login if enabled
if settings.DJANGO_ADMIN_FORCE_ALLAUTH:
    admin.autodiscover()
    admin.site.login = secure_admin_login(admin.site.login)  # type: ignore[method-assign]


@admin.register(User)
class UserAdmin(auth_admin.UserAdmin):
    form = UserAdminChangeForm
    add_form = UserAdminCreationForm

    # Edit view fieldsets
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (_("Personal info"), {"fields": ("name", "phone_number", "gender")}),
        (_("Address info"), {"fields": ("division", "district", "upazila")}),
        (_("Agent info"), {"fields": ("id_type", "created_by")}),
        (_("Permissions"), {
            "fields": (
                "is_active",
                "is_staff",
                "is_superuser",
                "groups",
                "user_permissions",
            ),
        }),
        (_("Important dates"), {"fields": ("last_login", "date_joined", "created_at")}),
    )

    # Fields when adding a new user from admin
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email",
                    "password1",
                    "password2",
                    "name",
                    "phone_number",
                    "gender",
                    "division",
                    "district",
                    "upazila",
                    "id_type",
                    "created_by",
                ),
            },
        ),
    )

    # List display in user list
    list_display = ["id","email", "name", "phone_number", "division", "is_superuser", "is_staff", "id_type", "created_by", "created_at"]

    # Searchable fields
    search_fields = ["email", "name", "phone_number", "division", "district"]

    # Ordering in admin list
    ordering = ["id"]
    # filter horizontal

    # Readonly fields
    readonly_fields = ["created_at", "last_login", "date_joined"]

# Profile Admin
@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'id_type','word_balance', 'unique_id', 'created_at', 'updated_at')
    search_fields = ('user__email', 'unique_id')
    list_filter = ('id_type',)

@admin.register(Platform)
class PlatformAdmin(admin.ModelAdmin):
    list_display = ['name', 'is_active', 'offer_count']
    list_filter = ['is_active']
    search_fields = ['name']

    @admin.display(description="Offer সংখ্যা")
    def offer_count(self, obj):
        return obj.offers.count()


# Payment Admin
@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'profile','offer',  'amount', 'status', 'created_at')
    search_fields = ('profile__user__email',)
    list_filter = ('status',)

# Offer Admin
class PlatformInline(admin.TabularInline):
    model = Offer.allowed_platforms.through  # through model ব্যবহার করা হচ্ছে
    extra = 1
    verbose_name = "প্ল্যাটফর্ম"
    verbose_name_plural = "প্ল্যাটফর্মসমূহ"


@admin.register(Offer)
class OfferAdmin(admin.ModelAdmin):
    list_display = ['name', 'tokens', 'price', 'duration_days', 'is_active', 'platform_count']
    inlines = [PlatformInline]

    @admin.display(description="প্ল্যাটফর্ম সংখ্যা")
    def platform_count(self, obj):
        return obj.allowed_platforms.count()

# Subscription Admin
@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('profile', 'offer', 'start_date', 'end_date', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('profile__user__email', 'offer__name')