from django.urls import path
from game import views
urlpatterns = [path('', views.home, name='home'), path('api/rooms/', views.create_room, name='create_room'), path('room/<str:code>/', views.room, name='room')]
