from django.shortcuts import render
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework import viewsets, permissions
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User, Profile, Payment, Subscription, Offer
from .serializers import UserSerializer, OfferSerializer, SubscriptionSerializer
from rest_framework import status
from django.contrib.auth import authenticate
from rest_framework.views import APIView
from datetime import datetime, timedelta, timezone
import jwt
from django.conf import settings
from users.services.email_service import send_reset_email
from users.authentication import CookieJWTAuthentication
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.views import TokenRefreshView
from users.serializers import CookieTokenRefreshSerializer
from rest_framework_simplejwt.serializers import TokenVerifySerializer
from django.utils.timezone import now
from datasheet.models import Spreadsheet
from users.models import CustomerOrder, OrderForm
from users.serializers import CustomerOrderSerializer
from man_agent.utils import distribute_agent_commission
from django.db import transaction
from rest_framework.exceptions import ValidationError
# Create your views here.
# Custom refresh token serializers, this set token to cookies after refresh

class CookieTokenRefreshView(TokenRefreshView):
    serializer_class = CookieTokenRefreshSerializer

    def finalize_response(self, request, response, *args, **kwargs):

        access = response.data.get('access')
        refresh = response.data.get('refresh')

        if access:
            response.set_cookie("access_token",
            access,
            httponly=True,
            secure=False,
            samesite="Lax",

            )

        if response.data.get('refresh'):
            response.set_cookie(
                'refresh_token',
                response.data['refresh'], 
                httponly=True,
                secure=False,
                samesite='Lax'
            )
            response.data = {}
            
        return super().finalize_response(request, response, *args, **kwargs)



# cuotm verify token view
class CookieTokenVerifyView(TokenRefreshView):
    serializer_class = TokenVerifySerializer

    def post(self, request, *args, **kwargs):

        # get token from cookie
        token = request.COOKIES.get('access_token')

        # get token from cookie, if not cookie take form body
        if not token:
            token = request.data.get('token')
        
        # if not token
        if not token:
            return Response({
                'detail': "Token is required in cookie ro bobe"
            }, status=status.HTTP_400_BAD_REQUEST)

        # serializer body data overwrite
        serializer = self.get_serializer(data={'token': token})
        try:
            serializer.is_valid(raise_exception=True)
            return Response({}, status=status.HTTP_200_OK)
        except Exception:
            return Response({"detail": "Token is invalid or expired"}, 
                status=status.HTTP_401_UNAUTHORIZED)

class UserViewSet(viewsets.ModelViewSet):
    authentication_classes = [CookieJWTAuthentication]
    
    queryset = User.objects.all()
    serializer_class = UserSerializer
    lookup_field = 'id'



    def get_permissions(self):
        if self.action in ['create_user']:
            return [AllowAny()]
        elif self.action in ['me', 'get_form_id']:
            return [IsAuthenticated()]
        return [IsAdminUser()]

    @action(detail=False, methods=['get'], url_path='me')
    def me(self, request):
        print(f"Authenticated User: {request.user}")
        user = request.user
        serializer = self.get_serializer(user)

        first_sheet = Spreadsheet.objects.filter(user=user).first()

        data = serializer.data
        data['sheet_id'] = first_sheet.id if first_sheet else None

        return Response(data)
    @action(detail=False, methods=['get'], url_path='get-form-id')
    def get_form_id(self, request):
        # OneToOneField থাকলে সরাসরি অ্যাক্সেস করা যায়
        # যদি order_form না থাকে তবে create হবে
        order_form, created = OrderForm.objects.get_or_create(user=request.user)
        return Response({'form_id': str(order_form.form_id)})   

    @action(detail=False, methods=['post'], url_path='create_user', permission_classes=[AllowAny] )
    def create_user(self, request):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()

            # JWT Token generation
            refresh = RefreshToken.for_user(user)

            return Response({
                "message": "User created successfully",
                "access": str(refresh.access_token),
                "refresh": str(refresh)
            }, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    """email + password login and JWT token generate
    """


    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        password = request.data.get("password")

        user = authenticate(request, email=email, password=password)
        if user is None:
            return Response({"error": "Invalid email or password"}, status=status.HTTP_401_UNAUTHORIZED)


        # JWT Token generation
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        refresh_token = str(refresh)

        response = Response({
            "user": {
                "id": user.id,
                "email": user.email
            },
            "message": "Login successful"
            }, status=status.HTTP_200_OK
        )

        # Httponly cookie set
        response.set_cookie(key='access_token',
        value=access_token,
        httponly=True,
        samesite="Lax", # its in dev, production 'strict' , None
        secure=False,#HTTPS True, dev False
        path='/',
        

        )
        response.set_cookie(
            key="refresh_token", 
            value=refresh_token,
            httponly=True,
            samesite="Lax",
            secure=False,
            path='/',
        )

        return response
    


class LogoutView(APIView):
    permission_classes = [AllowAny]


    def post(self, request):

        try:
            refresh_token = request.data.get('refresh') or request.COOKIES.get('refresh_token')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            response = Response({"message": "Successfully logged out"}, status=status.HTTP_205_RESET_CONTENT)

            # delete cookie from browser
            response.delete_cookie('access_token')
            response.delete_cookie('refresh_token')
            return response
        
        except Exception as e:
            return Response({'error': "Invalid token or already logged out"}, status=status.HTTP_400_BAD_REQUEST)




class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get('email')

        if not email:
            return Response(
                {"error": 'Email is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:

            # security best practice

            return Response(
                {'message': 'If email exists, reset link sent'}, 
                status=status.HTTP_200_OK
            )

        #  JWT reset token
        payload = {
            'user_id': user.id, 
            'type': 'password_reset', 
            'exp': datetime.now() + timedelta(minutes=15),
        }

        token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
        if isinstance(token, bytes):
            token = token.decode("utf-8")

        reset_link = f"http://localhost:3000/reset-password?token={token}"

        # send email
        send_reset_email(user.email, reset_link)

        return Response(
           { "message": 'if email exists, reset link sent'},
           status=status.HTTP_200_OK
        )


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]


    def post(self, request):
        token = request.data.get('token')
        new_password = request.data.get('new_password')

        if not token or not new_password:
            return Response({"error": "Token and password are required"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])

        except jwt.ExpiredSignatureError:
            return Response({"error": "Token expired"}, status=400)
        except jwt.InvalidTokenError:
            return Response({'error': 'Invalid token'}, status=400)
        
        try:
            user = User.objects.get(id=payload['user_id'])
        
        except User.DoesNotExist:
            return Response({'error': "User not found"}, status=404)

        user.set_password(new_password)
        user.save()

        return Response({'message': "password reset successfully"}, status=200)



class OfferViewSet(viewsets.ReadOnlyModelViewSet):
    authentication_classes = [CookieJWTAuthentication]
    queryset = Offer.objects.filter(is_active=True)
    serializer_class = OfferSerializer
    permission_classes = [IsAuthenticated]


class SubscriptionViewSet(viewsets.ModelViewSet):
    authentication_classes = [CookieJWTAuthentication]
    serializer_class = SubscriptionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Subscription.objects.filter(profile__user=self.request.user)

    def perform_create(self, serializer):
        payment_id = self.request.data.get('payment_id')
        try:
            
            with transaction.atomic():
            
                payment = Payment.objects.select_for_update().get(id=payment_id)
                if payment.status == 'paid':

                    serializer.save(profile=self.request.user.profile, payment=payment, is_active=True)


                else:
                    raise ValidationError('Payment is not completed yet.')
        except Payment.DoesNotExist:
            raise ValidationError('Invalid Payment id')
        
                
                
class OrderSubmitView(viewsets.ModelViewSet):
    queryset = CustomerOrder.objects.all()
    serializer_class = CustomerOrderSerializer
    
    def get_permissions(self):
        if self.action == 'create':
            return [permissions.AllowAny()]

        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return CustomerOrder.objects.filter(user=self.request.user).order_by('-created_at')
        return CustomerOrder.objects.none()

    def perform_create(self, serializer):
        return serializer.save()
    
    def perform_update(self, serializer):
        serializer.save()





def get_order_form_link(user):
    
    try:
        order_form = OrderForm.objects.get(user=user)


        frontend_base_url = 'http://localhost:3000/orders'


       
        return f'{frontend_base_url}/{order_form.form_id}'
    except OrderForm.DoesNotExist:
        return None


