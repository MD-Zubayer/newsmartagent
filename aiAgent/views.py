from django.shortcuts import render
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from aiAgent.models import AgentAI
from aiAgent.serializers import AgentAISerializer, AgentAIListSerializer
# Create your views here.


class AgentAIViewSet(viewsets.ModelViewSet):

    queryset = AgentAI.objects.all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):

        """
        Determines which serializer to use for which action
        """
        if self.action in ['create', 'update', 'partial_update']:
            return AgentAISerializer
        return AgentAIListSerializer

    def perform_create(self, serializer):
        """
        Automatically add the currently logged in user when creating a new Agent,
        Saving data about the user from the request
        """
        serializer.save(user=self.request.user)

    def get_queryset(self):

        """_summary_ 
        Returning only the current user's agents
        This ensures that user 1 cannot see user 2's data.
        """
        return AgentAI.objects.filter(user=self.request.user).order_by('-created_at')

    

