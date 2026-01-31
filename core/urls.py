from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('process/', views.process_image, name='process'),

    # New API Paths
    path('api/quiz/', views.api_generate_quiz, name='api_quiz'),
    path('api/define/', views.api_define_word, name='api_define'),
    path('api/chat/', views.api_chat, name='api_chat'),
    path('api/mindmap/', views.api_mindmap, name='api_mindmap'),
    path('api/rewrite/', views.api_rewrite, name='api_rewrite'),
    path('download-pack/', views.download_study_pack, name='download_pack'),
]