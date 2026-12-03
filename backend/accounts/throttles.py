from rest_framework.throttling import SimpleRateThrottle


class LoginRateThrottle(SimpleRateThrottle):
    """
    Limits login attempts to the rate set under "login" in
    REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] (5 per minute).

    The key is the client IP, since nobody is logged in yet at this point.
    Going over the limit gets a 429 from DRF.
    """

    scope = "login"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }
