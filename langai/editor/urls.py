from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/',       views.dashboard_view,    name='dashboard'),
    path('',                 views.editor_view,        name='editor'),
    path('history/',         views.history_view,       name='history'),
    path('save/',            views.save_document,      name='save_document'),
    path('delete/<int:pk>/', views.delete_document,    name='delete_document'),
    path('speech/save/',     views.save_speech_history,name='save_speech'),
    path('document/',      views.process_document, name='process_document'),
    path('export/',        views.export_result,     name='export_result'),
]