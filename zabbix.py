#!/usr/bin/env python3

import subprocess
import os
import sys
import urllib.request
from pathlib import Path


USER = "ubuntu"
HOME = Path("/home/ubuntu")
KUBECONFIG = HOME / ".kube/config"

TMP = Path("/tmp")
ERROR = TMP / "error.log"

def run(command, check=True, **kwargs):
    """Execute a shell command."""
    print(f"\n>>> {' '.join(map(str, command))}")

    try:
        subprocess.run(
            command,
            check=check,
            **kwargs
        )
    except subprocess.CalledProcessError as error:
        with open(ERROR, "a") as f:
            f.write(f"Command failed: {error}\n")
        raise

    
def download(url, destination):
    """Download a file."""
    print(f"\nDownloading {url}")

    urllib.request.urlretrieve(url, destination)


def install_docker():
    print("\nInstalling Docker...")

    run(["sudo", "apt-get", "update"])

    run([
        "sudo", "apt-get", "install", "-y",
        "ca-certificates", "curl"
    ])

    docker_script = TMP / "get-docker.sh"

    download(
        "https://get.docker.com",
        docker_script
    )

    run(["sudo", "sh", str(docker_script)])

    run([
        "sudo", "usermod", "-aG", "docker", USER
    ])

def configure_zabbix():
    print("\nConfiguring Zabbix...")
    repo_dir = TMP / "wordpress-k8s-zabbix"
    run([
        "git", "clone", "https://github.com/blackmagic-master/wordpress-k8s-zabbix.git"
    ], cwd=TMP)
    run([
        "docker", "compose", "-f", str(repo_dir / "zabbix/docker-compose.yaml"), "up", "-d"
    ], cwd=repo_dir)


def main():
    try:
        install_docker()
        configure_zabbix()

        print("\nProvisioning completed successfully!")

    except subprocess.CalledProcessError as error:
        print(f"\nCommand failed: {error}")
        sys.exit(1)

    except Exception as error:
        print(f"\nProvisioning failed: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
