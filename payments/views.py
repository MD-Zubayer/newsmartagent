from django.shortcuts import render
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework import viewsets
from users.models import User, Profile, Payment, Subscription, Offer
from users.serializers import  OfferSerializer, SubscriptionSerializer
from payments.serializers import PaymentSerializer
from rest_framework import status
from rest_framework.views import APIView
from datetime import datetime, timedelta, timezone
from django.conf import settings
from users.authentication import CookieJWTAuthentication
from rest_framework.exceptions import ValidationError
from django.utils.timezone import now
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from .services.sslcommerz import create_sslcomerz_session

# Create your views here.








class PaymentViewSet(viewsets.ModelViewSet):
    authentication_classes = [CookieJWTAuthentication]
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(profile__user=self.request.user)

    def create(self, request, *args, **kwargs):
        offer_id = request.data.get('offer_id')

        try:
            offer = Offer.objects.get(id=offer_id)
            profile = request.user.profile

            payment = Payment.objects.create(
                profile=profile,
                offer=offer,
                amount=offer.price,
                status="pending"
            )

            gateway_url = create_sslcomerz_session(payment)

            return Response({
                "payment_id": payment.id,
                "amount": offer.price,
                "gateway_url": gateway_url
            })

        except Offer.DoesNotExist:
            return Response({"error": "Invalid offer"}, status=400)



@csrf_exempt
def sslcomerz_ipn(request):
    if request.method == "POST":
        data = request.POST.dict()

        tran_id = data.get("tran_id")
        val_id = data.get("val_id")
        status_val = data.get("status")

        try:
            payment = Payment.objects.get(id=tran_id)

            if status_val in ["VALID", "VALIDATED"]:
                payment.status = "paid"
                payment.transaction_id = val_id
            else:
                payment.status = "failed"

            payment.save()

            return JsonResponse({"message": "OK"})

        except Payment.DoesNotExist:
            return JsonResponse({"error": "Payment not found"}, status=404)
