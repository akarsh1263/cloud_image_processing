
from locust import HttpUser, task, between


class ImageProcessingUser(HttpUser):

    wait_time = between(1, 2)

    @task
    def benchmark(self):
        self.client.get(
            "/benchmark?intensity=2",
            name="/benchmark"
        )
