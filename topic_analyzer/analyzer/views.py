from rest_framework import viewsets,generics,permissions,status
from rest_framework.response import Response
from django.contrib.auth.models import User
from .models import Topic
from .serializers import TopicSerializer,TopicDetailSerializer
from .auth_serializers import RegisterSerializer
from .tasks import crawl_topic

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

class TopicViewSet(viewsets.ModelViewSet):
    serializer_class = TopicSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Topic.objects.filter(user=self.request.user).order_by('-created_at')
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return TopicDetailSerializer
        return TopicSerializer
    def create(self,request,*args,**kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        topic = serializer.save(status='pending',user=request.user)
        crawl_topic.delay(str(topic.id))
        return Response(TopicSerializer(topic).data,status=status.HTTP_201_CREATED)
