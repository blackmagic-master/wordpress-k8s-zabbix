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


def install_kubectl():
    print("\nInstalling kubectl...")

    kubectl = TMP / "kubectl"

    download(
        "https://dl.k8s.io/release/v1.30.1/bin/linux/amd64/kubectl",
        kubectl
    )

    run([
        "sudo", "install", "-m", "0755",
        str(kubectl),
        "/usr/local/bin/kubectl"
    ])

    run(["kubectl", "version", "--client"])


def install_minikube():
    print("\nInstalling Minikube...")

    minikube = TMP / "minikube"

    download(
        "https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64",
        minikube
    )

    run([
        "sudo", "install", "-m", "0755",
        str(minikube),
        "/usr/local/bin/minikube"
    ])


def cleanup():
    print("\nCleaning temporary files...")

    for filename in [
        "get-docker.sh",
        "kubectl",
        "minikube"
    ]:
        path = TMP / filename

        if path.exists():
            path.unlink()


def start_minikube():
    print("\nStarting Minikube...")

    run([
        "sudo", "-u", USER, "-H",
        "minikube", "start",
        "--driver=docker",
        "--force-systemd"
    ])

    env = os.environ.copy()
    env["KUBECONFIG"] = str(KUBECONFIG)

def wordpress_deployment():
    print("\nDeploying WordPress...")
    env = os.environ.copy()
    env["KUBECONFIG"] = str(KUBECONFIG)

    run(
                ["kubectl", "create", "namespace", "wordpress"],
                env=env
    )

    run(
                ["git", "clone", "https://github.com/blackmagic-master/wordpress-k8s-zabbix.git"],
                env=env
    )

    run(
                ["kubectl", "apply", "-k", "wordpress-k8s-zabbix/kubernetes"],
                env=env
    )

    run(
        ["sudo", "apt-get", "install", "-y", "socat"],
        env=env
    )

    run(
        ["sudo",
         "-u",
         "root",
         "socat",
         "TCP-LISTEN:80,fork,reuseaddr",
         "TCP:$(sudo -u ubuntu minikube ip):80", "&"
         ],
        env=env
    )

    run(
        ["minikube", "addons", "enable", "ingress"],
        env=env
    )

def main():
    try:
        install_docker()
        install_kubectl()
        install_minikube()
        cleanup()
        start_minikube()
        wordpress_deployment()

        print("\nProvisioning completed successfully!")

    except subprocess.CalledProcessError as error:
        print(f"\nCommand failed: {error}")
        sys.exit(1)

    except Exception as error:
        print(f"\nProvisioning failed: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
