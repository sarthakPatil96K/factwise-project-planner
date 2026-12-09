from django.urls import path
from planner.views import api, health
urlpatterns = [path('', health), path('api/<str:resource>/<str:action>/', api)]
