import uuid

from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import CoachingSession
from .serializers import CoachingSessionSerializer, MeSerializer, coach_summary


class TokenObtainView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'auth'

    def post(self, request):
        username = request.data.get('username') if hasattr(request.data, 'get') else None
        password = request.data.get('password') if hasattr(request.data, 'get') else None
        user = None
        if isinstance(username, str) and isinstance(password, str):
            user = authenticate(request=request, username=username, password=password)
        if user is None or not user.is_active:
            return Response({'detail': 'Invalid username or password.'},
                            status=status.HTTP_400_BAD_REQUEST)
        token, _ = Token.objects.get_or_create(user=user)
        return Response({'token': token.key, 'coach': coach_summary(user)})


class MeView(APIView):
    def get(self, request):
        return Response(MeSerializer(request.user).data)


class SessionListCreateView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'sessions'

    def get(self, request):
        qs = (CoachingSession.objects.filter(coach=request.user)
              .select_related('coach').prefetch_related('attendees'))
        data = CoachingSessionSerializer(qs, many=True).data
        return Response({'count': len(data), 'results': data})

    def post(self, request):
        ser = CoachingSessionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        obj, created = ser.save_for(request.user)
        return Response(CoachingSessionSerializer(obj).data,
                        status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class SessionDetailView(APIView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'sessions'

    def get(self, request, client_uuid):
        try:
            client_uuid = uuid.UUID(client_uuid)  # tolerate upper/lower case
        except ValueError:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        obj = (CoachingSession.objects.filter(coach=request.user, client_uuid=client_uuid)
               .select_related('coach').prefetch_related('attendees').first())
        if obj is None:
            return Response({'detail': 'Not found.'}, status=status.HTTP_404_NOT_FOUND)
        return Response(CoachingSessionSerializer(obj).data)
