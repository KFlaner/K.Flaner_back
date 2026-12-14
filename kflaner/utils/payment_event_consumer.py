import asyncio
import logging
from typing import Any

import nats
from asgiref.sync import sync_to_async
from django.conf import settings
from django.db import close_old_connections
from nats.errors import TimeoutError as FetchTimeout

from kflaner.controllers.payment_events import handle_payment_message

logger = logging.getLogger(__name__)

FETCH_TIMEOUT_SECONDS = 1.0


class PaymentEventConsumer:
    def __init__(self) -> None:
        self._running = False

    def run(self) -> None:
        self._running = True
        asyncio.run(self._consume())

    def stop(self, *_signal_args: Any) -> None:
        self._running = False

    async def _consume(self) -> None:
        connection = await nats.connect(settings.NATS_URL, name="kflaner-back", max_reconnect_attempts=-1)
        try:
            # Durable pull consumer: JetStream remembers what was acked, so a restart resumes where it stopped.
            subscription = await connection.jetstream().pull_subscribe(
                settings.NATS_PAYMENT_STATUS_SUBJECT,
                durable=settings.NATS_CONSUMER_DURABLE,
            )
            logger.info("Consuming %s as %s.", settings.NATS_PAYMENT_STATUS_SUBJECT, settings.NATS_CONSUMER_DURABLE)
            while self._running:
                await self._consume_next(subscription)
        finally:
            await connection.drain()

    async def _consume_next(self, subscription: Any) -> None:
        try:
            messages = await subscription.fetch(1, timeout=FETCH_TIMEOUT_SECONDS)
        except FetchTimeout:
            return
        for message in messages:
            await sync_to_async(self._process)(message.data)
            await message.ack()

    def _process(self, raw: bytes) -> None:
        close_old_connections()
        handle_payment_message(raw)
