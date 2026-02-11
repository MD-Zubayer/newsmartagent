from django.urls import path
from payments.views import ManualPaymentCreateView



urlpatterns = [
    path('manual/', ManualPaymentCreateView.as_view(), name='payment_manual'),
]
