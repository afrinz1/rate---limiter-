
from locust import HttpUser, task, constant


class GatekeeperUser(HttpUser):

    wait_time = constant(0)

    def on_start(self):
        self.headers = {
            "X-API-KEY": "9XATJg4ve8MxgZfOIU2D8svgKhFtXZfbryI4ur8UszM"
        }

    @task
    def test_rate_limit(self):
        self.client.get(
            "/api/policy/test-rate-limit/",
            headers=self.headers,
            name="Gatekeeper Rate Limit"
        )
