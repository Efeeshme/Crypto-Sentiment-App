from django.urls import path
from . import views


urlpatterns = [
    path('index/', views.index, name='index'),
    path('', views.user_input, name='user_input'),
    path('analyze/', views.analyze, name='analyze'),
]