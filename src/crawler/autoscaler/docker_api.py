"""The few calls of the Docker Engine API the autoscaler needs.

Spoken over the Docker socket with httpx, which the project already
uses, so no Docker library is added (decision D-074). The socket is
mounted in the autoscaler container only.

A new worker is a copy of a running worker of the same service: same
image, environment, command, network and compose labels, with the next
container number, so that `docker compose ps` and `docker compose down`
treat it as part of the service.
"""

import socket
from dataclasses import dataclass
from typing import Any

import httpx

SOCKET = "/var/run/docker.sock"
PROJECT = "com.docker.compose.project"
SERVICE = "com.docker.compose.service"
NUMBER = "com.docker.compose.container-number"


@dataclass(frozen=True)
class Container:
    id: str
    name: str
    state: str  # running, exited, ...
    number: int

    @property
    def worker_name(self) -> str:
        """The Celery name of the worker in it: the hostname is the short id."""
        return f"worker@{self.id[:12]}"


class Docker:
    def __init__(self, socket_path: str = SOCKET, timeout: float = 30.0):
        self.http = httpx.Client(
            transport=httpx.HTTPTransport(uds=socket_path),
            base_url="http://docker",
            timeout=timeout,
        )

    def own_project(self) -> str:
        """The compose project of the container this code runs in."""
        me = self.http.get(f"/containers/{socket.gethostname()}/json")
        me.raise_for_status()
        return me.json()["Config"]["Labels"][PROJECT]

    def containers(self, project: str, service: str) -> list[Container]:
        filters = f'{{"label":["{PROJECT}={project}","{SERVICE}={service}"]}}'
        answer = self.http.get("/containers/json", params={"all": "true", "filters": filters})
        answer.raise_for_status()
        return sorted(
            (
                Container(
                    id=item["Id"],
                    name=item["Names"][0].lstrip("/"),
                    state=item["State"],
                    number=int(item["Labels"].get(NUMBER, "0")),
                )
                for item in answer.json()
            ),
            key=lambda container: container.number,
        )

    def add_like(self, template: Container, project: str, service: str, number: int) -> str:
        """Create and start a copy of `template` as container `number`. Returns its id."""
        source = self.http.get(f"/containers/{template.id}/json")
        source.raise_for_status()
        info: dict[str, Any] = source.json()
        config = info["Config"]
        host = info["HostConfig"]
        networks = info["NetworkSettings"]["Networks"]
        labels = {**config["Labels"], NUMBER: str(number), "com.docker.compose.oneoff": "False"}
        labels.pop("com.docker.compose.container-number", None)
        labels[NUMBER] = str(number)
        body = {
            "Image": config["Image"],
            "Env": config["Env"],
            "Cmd": config["Cmd"],
            "Entrypoint": config.get("Entrypoint"),
            "WorkingDir": config.get("WorkingDir", ""),
            "Labels": labels,
            "StopSignal": config.get("StopSignal"),
            "HostConfig": {
                "Init": host.get("Init"),
                "NetworkMode": host.get("NetworkMode"),
                "RestartPolicy": host.get("RestartPolicy"),
                "ShmSize": host.get("ShmSize"),
            },
            "NetworkingConfig": {
                "EndpointsConfig": {name: {"Aliases": [service]} for name in networks}
            },
        }
        created = self.http.post(
            "/containers/create", params={"name": f"{project}-{service}-{number}"}, json=body
        )
        created.raise_for_status()
        new_id = created.json()["Id"]
        self.http.post(f"/containers/{new_id}/start").raise_for_status()
        return new_id

    def stop_and_remove(self, container: Container, grace_seconds: int) -> None:
        """Stop gracefully (Celery finishes the task it runs), then remove."""
        self.http.post(
            f"/containers/{container.id}/stop",
            params={"t": grace_seconds},
            timeout=grace_seconds + 30,
        )
        self.http.delete(f"/containers/{container.id}", params={"force": "true"})

    def remove(self, container: Container) -> None:
        self.http.delete(f"/containers/{container.id}", params={"force": "true"})
