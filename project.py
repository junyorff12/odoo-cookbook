#!/usr/bin/env python3
"""Generate and run the local Docker development environment for this Odoo checkout."""

import os
import subprocess
import sys
from pathlib import Path
from textwrap import dedent


PROJECT_DIR = Path(__file__).resolve().parent
DOCKER_DIR = PROJECT_DIR / ".odoo-docker"
COMPOSE_FILE = DOCKER_DIR / "docker-compose.yaml"

COMPOSE = dedent("""\
    name: ${ODOO_PROJECT_NAME:-odoo-dev}
    services:
      postgres:
        image: postgres:16
        environment:
          POSTGRES_USER: ${ODOO_DB_USER:-odoo}
          POSTGRES_PASSWORD: ${ODOO_DB_PASSWORD:-odoo}
        ports:
          - "${ODOO_PG_PORT:-5432}:5432"
        volumes:
          - postgres_data:/var/lib/postgresql/data
        healthcheck:
          test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER}"]
          interval: 5s
          timeout: 5s
          retries: 10

      odoo:
        build:
          context: .
          dockerfile: Dockerfile
        depends_on:
          postgres:
            condition: service_healthy
        command:
          - python3
          - odoo-bin
          - --db_host=postgres
          - --db_port=5432
          - --db_user=${ODOO_DB_USER:-odoo}
          - --db_password=${ODOO_DB_PASSWORD:-odoo}
          - --config=/etc/odoo/odoo.conf
          - --addons-path=/opt/odoo/odoo/addons,/opt/odoo/addons
          - --data-dir=/var/lib/odoo
          - --dev=xml,qweb,access
        ports:
          - "${ODOO_PORT:-8069}:8069"
          - "${ODOO_LONGPOLLING_PORT:-8072}:8072"
        volumes:
          - .:/opt/odoo
          - ./.odoo-docker/odoo.conf:/etc/odoo/odoo.conf:ro
          - odoo_data:/var/lib/odoo

    volumes:
      postgres_data:
      odoo_data:
""")


class Project:
    def load_env(self):
        env_file = PROJECT_DIR / ".env"
        if not env_file.exists():
            return {}

        values = {}
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[key.strip()] = value
        return values

    def configure(self):
        master_password = os.environ.get(
            "ODOO_MASTER_PASSWORD",
            self.load_env().get("ODOO_MASTER_PASSWORD", "admin"),
        )
        if "\n" in master_password or "\r" in master_password:
            raise ValueError("ODOO_MASTER_PASSWORD não pode conter quebras de linha")
        DOCKER_DIR.mkdir(parents=True, exist_ok=True)
        COMPOSE_FILE.write_text(COMPOSE, encoding="utf-8")
        odoo_config = DOCKER_DIR / "odoo.conf"
        odoo_config.write_text(
            f"[options]\nadmin_passwd = {master_password}\n",
            encoding="utf-8",
        )
        odoo_config.chmod(0o600)
        print(f"Configuração gerada em {COMPOSE_FILE.relative_to(PROJECT_DIR)}")

    def compose(self, *args):
        self.configure()
        subprocess.run(
            [
                "docker",
                "compose",
                "--project-directory",
                str(PROJECT_DIR),
                "-f",
                str(COMPOSE_FILE),
                *args,
            ],
            cwd=PROJECT_DIR,
            check=True,
        )

    def up(self):
        self.compose("up", "-d", "--build")

    def down(self):
        self.compose("down")

    def logs(self):
        self.compose("logs", "-f")

    def rebuild(self):
        self.compose("build", "--no-cache")
        self.compose("up", "-d")


def main():
    project = Project()
    commands = {
        "configure": project.configure,
        "up": project.up,
        "down": project.down,
        "logs": project.logs,
        "rebuild": project.rebuild,
    }
    command = sys.argv[1] if len(sys.argv) > 1 else "configure"
    if command not in commands:
        print(f"Comando desconhecido: {command}", file=sys.stderr)
        print(f"Comandos disponíveis: {', '.join(commands)}", file=sys.stderr)
        return 2
    commands[command]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
