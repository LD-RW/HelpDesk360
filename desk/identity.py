import logging
import time

import requests
from authlib.integrations.django_client import OAuth
from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from rest_framework.authentication import BaseAuthentication, SessionAuthentication

from .models import Person

protocol = "/protocol/openid-connect/"
provider = OAuth().register(
    "desk",
    client_id="desk",
    client_secret=settings.OIDC_SECRET,
    authorize_url=settings.ISSUER + protocol + "auth",
    access_token_url=settings.OIDC_INTERNAL + protocol + "token",
    issuer=settings.ISSUER,
    jwks_uri=settings.OIDC_INTERNAL + protocol + "certs",
    client_kwargs={
        "scope": "openid email",
        "code_challenge_method": "S256",
        "default_timeout": 8,
    },
)


class Session(BaseAuthentication):
    def authenticate_header(self, request):
        return "Session"

    def authenticate(self, request):
        pk = request.session.get("person")
        if not pk:
            return None
        user = Person.objects.select_related("team").filter(pk=pk, active=True).first()
        if not user:
            return None
        SessionAuthentication().enforce_csrf(request)
        return user, None


def login(request):
    return provider.authorize_redirect(
        request, settings.ORIGIN + "/auth/callback", prompt="login"
    )


@transaction.atomic
def identify(claims):
    if claims.get("email_verified") is not True or claims["iss"] != settings.ISSUER:
        raise ValueError
    actor = Person.objects.select_for_update().get(
        email=claims["email"].lower(), active=True
    )
    if not claims["sub"] or actor.subject not in (None, claims["sub"]):
        raise ValueError
    if not actor.subject:
        actor.subject = claims["sub"]
        actor.save(update_fields=["subject"])
    return actor


def callback(request):
    try:
        token = provider.authorize_access_token(request, leeway=0)
        claims = token["userinfo"]
        lifetime = int(claims["exp"] - time.time())
        if lifetime <= 0:
            raise ValueError
        actor = identify(claims)
    except Exception as exc:  # noqa: BLE001 - fail closed for any provider failure
        logging.getLogger("django").warning(
            '{"event":"oidc_failure","type":"%s"}', type(exc).__name__
        )
        # Never log token payloads, authorization codes or provider errors.
        return HttpResponse(
            "Sign-in failed. Return to /auth/login or contact the pilot operator.",
            status=401,
            content_type="text/plain",
        )
    request.session.flush()
    request.session["person"] = actor.pk
    request.session["refresh"] = token.get("refresh_token")
    request.session.set_expiry(min(lifetime, settings.SESSION_COOKIE_AGE))
    return redirect("/")


@require_POST
def logout(request):
    refresh = request.session.get("refresh")
    request.session.flush()
    if refresh:
        try:
            response = requests.post(
                settings.OIDC_INTERNAL + protocol + "logout",
                data={
                    "client_id": "desk",
                    "client_secret": settings.OIDC_SECRET,
                    "refresh_token": refresh,
                },
                timeout=5,
            )
            response.raise_for_status()
        except requests.RequestException:
            logging.getLogger("django").warning('{"event":"provider_logout_failed"}')
    return redirect("/")
