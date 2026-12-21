"""Authenticated WebSocket consumer for real-time CallerIQ screen-pop events."""

import logging

from channels.generic.websocket import AsyncJsonWebsocketConsumer

from apps.accounts.models import UserRole

logger = logging.getLogger(__name__)


class CallerScreenPopConsumer(AsyncJsonWebsocketConsumer):
    """Delivers scoped caller screen-pop events to authorized representatives.

    - Unauthenticated / inactive connections are closed with code 4401.
    - Every authenticated user joins only `rep_<user_id>`.
    - ADMIN and MANAGER users also join `crm_supervisors`.
    - SALES_REP users never receive another representative's private caller details.
    """

    async def connect(self):
        user = self.scope.get("user")
        if not user or not user.is_authenticated or not getattr(user, "is_active", False):
            await self.close(code=4401)
            return

        self.user = user
        self.groups_joined = [f"rep_{user.id}"]
        if user.role in {UserRole.ADMIN, UserRole.MANAGER}:
            self.groups_joined.append("crm_supervisors")

        for group_name in self.groups_joined:
            await self.channel_layer.group_add(group_name, self.channel_name)

        await self.accept()
        await self.send_json(
            {
                "type": "connection.established",
                "user_id": str(user.id),
                "role": user.role,
            }
        )
        logger.info("ws_connected user_id=%s role=%s", user.id, user.role)

    async def disconnect(self, close_code):
        for group_name in getattr(self, "groups_joined", []):
            await self.channel_layer.group_discard(group_name, self.channel_name)
        user = getattr(self, "user", None)
        if user:
            logger.info("ws_disconnected user_id=%s code=%s", user.id, close_code)

    async def receive_json(self, content, **kwargs):
        if content.get("type") == "ping":
            await self.send_json({"type": "pong"})

    async def call_event(self, event):
        """Relay a call event from Redis Channels directly to this socket."""
        await self.send_json(
            {
                "type": "call.event",
                "event_type": event.get("event_type"),
                "screen_pop": event.get("screen_pop"),
            }
        )
