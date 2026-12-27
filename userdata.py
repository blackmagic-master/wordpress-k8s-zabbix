#!/usr/bin/env python3

import subprocess
import os
import sys
import urllib.request
from pathlib import Path
import time

SERVER_IP_FILE = Path("/opt/server_ip")
USER = "ubuntu"
HOME = Path("/home/ubuntu")
KUBECONFIG = HOME / ".kube/config"

TMP = Path("/tmp")
ERROR = TMP / "error.log"

def get_server_ip():

    try:
        server_ip = SERVER_IP_FILE.read_text().strip()

        if not server_ip:
            raise ValueError("SERVER_IP file is empty")

        print(f"Zabbix Server IP: {server_ip}")

        return server_ip

    except FileNotFoundError:
        raise FileNotFoundError(
            f"Server IP file not found: {SERVER_IP_FILE}"
        )
    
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

def install_zabbix_agent2():
    print("\nInstalling Zabbix Agent 2...")

    package = TMP / "zabbix-release_latest_7.4+ubuntu26.04_all.deb"

    download(
        "https://repo.zabbix.com/zabbix/7.4/release/ubuntu/pool/main/z/zabbix-release/zabbix-release_latest_7.4+ubuntu26.04_all.deb",
        package
    )

    run([
        "sudo", "dpkg", "-i", str(package)
    ])

    run([
        "sudo", "apt-get", "update"
    ])

    run([
        "sudo", "apt-get", "install", "-y",
        "zabbix-agent2"
    ])

    run([
        "sudo", "systemctl", "enable", "zabbix-agent2"
    ])

    run([
        "sudo", "systemctl", "restart", "zabbix-agent2"
    ])

    print("\nZabbix Agent 2 installed and started successfully!")

def configure_zabbix_agent2():
    print("\nConfiguring Zabbix Agent 2...")

    server_ip = get_server_ip()

    config = Path("/etc/zabbix/zabbix_agent2.conf")

    result = subprocess.run(
        ["sudo", "cat", str(config)],
        capture_output=True,
        text=True,
        check=True
    )

    lines = result.stdout.splitlines()

    settings = {
        "Server": server_ip,
        "ServerActive": server_ip
    }

    for key, value in settings.items():
        found = False

        for i, line in enumerate(lines):
            if line.strip().startswith(f"{key}="):
                lines[i] = f"{key}={value}"
                found = True
                break

        if not found:
            lines.append(f"{key}={value}")

    updated_config = "\n".join(lines) + "\n"

    subprocess.run(
        ["sudo", "tee", str(config)],
        input=updated_config,
        text=True,
        stdout=subprocess.DEVNULL,
        check=True
    )

    run(["sudo", "systemctl", "enable", "zabbix-agent2"])
    run(["sudo", "systemctl", "restart", "zabbix-agent2"])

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

    # run(
    #     ["minikube", "addons", "enable", "ingress"],
    #     env=env
    # )

def start_wordpress_proxy():
    print("\nWaiting for WordPress NodePort...")

    env = os.environ.copy()
    env["KUBECONFIG"] = str(KUBECONFIG)

    while True:
        result = subprocess.run(
            ["kubectl", "describe", "svc", "wordpress"],
            capture_output=True,
            text=True,
            env=env
        )

        http_port = None

        for line in result.stdout.splitlines():
            if "NodePort" in line:
                parts = line.split()

                if len(parts) >= 3:
                    port = parts[2].split("/")[0]

                    if port.isdigit():
                        http_port = port
                        break

        if http_port:
            break

        print("WordPress NodePort not available. Retrying in 5 seconds...")
        time.sleep(5)

    print(f"WordPress HTTP NodePort: {http_port}")

    result = subprocess.run(
        [
            "sudo", "-u", USER, "-H",
            "minikube", "ip"
        ],
        capture_output=True,
        text=True,
        check=True
    )

    minikube_ip = result.stdout.strip()

    print(f"Minikube IP: {minikube_ip}")

    print("\nStarting WordPress HTTP proxy...")

    subprocess.Popen(
        [
            "sudo", "nohup",
            "socat",
            "TCP-LISTEN:80,fork,reuseaddr",
            f"TCP:{minikube_ip}:{http_port}"
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True
    )

    print(
        f"WordPress proxy started: "
        f"localhost:80 -> {minikube_ip}:{http_port}"
    )

def main():
    try:
        install_docker()
        install_kubectl()
        install_minikube()
        cleanup()
        start_minikube()
        wordpress_deployment()
        start_wordpress_proxy()
        install_zabbix_agent2()
        configure_zabbix_agent2()

        print("\nProvisioning completed successfully!")

    except subprocess.CalledProcessError as error:
        print(f"\nCommand failed: {error}")
        sys.exit(1)

    except Exception as error:
        print(f"\nProvisioning failed: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
