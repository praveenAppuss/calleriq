"""WebSocket URL routing for CallerIQ Django Channels."""

from django.urls import path

from .consumers import CallerScreenPopConsumer

websocket_urlpatterns = [
    path("ws/calls/", CallerScreenPopConsumer.as_asgi()),
]
