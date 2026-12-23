# Run on Ubuntu and Debian

Use these steps on a supported **Ubuntu** release such as Ubuntu 24.04 LTS, or on **Debian** such as Debian 13. Use a normal user account with sudo access. On Windows with Docker Desktop follow the [WSL guide](windows.md) instead. For Mint or another derivative, check the distribution's supported Docker instructions and resume at step 4. Never mix Debian and Ubuntu package sources.

## 1. Identify your release and existing packages

```bash
cat /etc/os-release
dpkg --print-architecture
dpkg-query -W docker.io docker-compose docker-compose-v2 podman-docker containerd runc 2>/dev/null || true
```

Check ID and VERSION_CODENAME. For Ubuntu 24.04 expect ubuntu and noble. Compare your system with the supported releases in the [Ubuntu instructions](https://docs.docker.com/engine/install/ubuntu/) or [Debian instructions](https://docs.docker.com/engine/install/debian/).

If Docker, Compose and Buildx already work, keep your installation and skip to step 4 after installing the basic tools below. On a host with conflicting packages or existing containers, inventory and back up existing workloads before following the vendor's migration steps. Avoid replacing existing sources or removing packages blindly.

```bash
sudo apt update
sudo apt install -y ca-certificates curl git openssl python3
```

## 2. Install Docker Engine on a clean host

The following commands are for Ubuntu or Debian itself. Run the entire block in **one Bash session**. It selects the distribution's signed Docker repository using its release codename. It refuses to overwrite an existing docker.sources file. Check for older Docker entries with `grep -R download.docker.com /etc/apt/sources.list* 2>/dev/null` first.

```bash
(
  set -eu
  . /etc/os-release
  case "$ID" in
    ubuntu) suite="${UBUNTU_CODENAME:-$VERSION_CODENAME}" ;;
    debian) suite="$VERSION_CODENAME" ;;
    *) echo "Use the setup guide for your distribution" >&2; exit 1 ;;
  esac
  test ! -e /etc/apt/sources.list.d/docker.sources || {
    echo "Docker sources already exist. Check them before continuing." >&2
    exit 1
  }
  repo="https://download.docker.com/linux/$ID"
  sudo install -m 0755 -d /etc/apt/keyrings
  sudo curl -fsSL "$repo/gpg" -o /etc/apt/keyrings/docker.asc
  sudo chmod a+r /etc/apt/keyrings/docker.asc
  sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF_APT
Types: deb
URIs: $repo
Suites: $suite
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF_APT
  sudo apt update
  sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
)
```

If the block stops, fix the first error before continuing. Check the repository and package candidate with `apt-cache policy docker-ce`. An unsupported codename, a proxy or an old duplicate source can prevent apt from finding a candidate. Keep signature checks enabled.

## 3. Start the service and authorize Docker

```bash
sudo systemctl enable --now docker
systemctl is-active docker
sudo docker run --rm hello-world
```

Expect active and a test container greeting. Enabling Docker starts it on future boots. The application launcher should run under your own account. A member of the docker group has [root-level privileges](https://docs.docker.com/engine/install/linux-postinstall/). Only add yourself if you administer this host and accept that access. For managed computers use an approved Docker context.

```bash
sudo usermod -aG docker "$USER"
```

Log out and back in, then reopen the terminal. If Docker already worked as your user, no membership change is needed.

## 4. Verify tools and start HelpDesk360

```bash
docker version
docker compose version
docker buildx version
python3 --version
openssl version
```

Require a Docker server and client, Compose v2 or newer, Buildx, Python 3.10 or newer and OpenSSL supporting -addext. PostgreSQL, Node and the Python application environment run in containers. No system pip installation is needed.

```bash
mkdir -p ~/projects
cd ~/projects
git clone --branch codex/helpdesk360 https://github.com/LD-RW/HelpDesk360.git
cd HelpDesk360
ops/up
docker compose ps
curl --cacert .private/cert/local.crt https://localhost:8443/health
```

If the repository is private use an authorized account. If you already have the implementation checkout, run the final three commands at its root. The first build downloads images and dependencies, initializes PostgreSQL and imports test accounts. Look for six running services and an ok health response.

## 5. Open the application and restart it

```bash
openssl x509 -in .private/cert/local.crt -noout -fingerprint -sha256
grep '^DEMO_PASSWORD=' .env
```

Compare the fingerprint with the certificate at [https://localhost:8443](https://localhost:8443/). Choose **University sign in** and enter `student` with the generated password after the equals sign. Keep that value private. Open [the local handbook](https://localhost:8443/docs/). See [first launch](launch.md) for loading optional examples before submitting your first ticket.

Stop with `docker compose stop` from the project root. Next time run

```bash
cd ~/projects/HelpDesk360
ops/up
```

If a service fails, inspect `sudo journalctl -u docker -b -n 60 --no-pager` and `docker compose logs --tail 40 api db gateway`. Check active group membership with `id -nG`. If signed package sources disagree, compare the URI, release and Signed-By entries with step 2. See [troubleshooting](../troubleshooting.md) for certificate, login, port and migration errors.
