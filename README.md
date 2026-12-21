# Three-Tier Task Tracker

A lightweight semester demo: static HTML/CSS/JavaScript frontend, Flask REST API, and PostgreSQL database. The API exposes health at `/api/health` and Prometheus metrics at `/metrics`.

## Architecture

```text
Browser -> Nginx frontend -> Flask API -> PostgreSQL
                   |              |
                   +---- Prometheus -> Grafana (optional profile)
```

Docker Compose runs the three application tiers. Kubernetes manifests are in `k8s/`. Terraform demonstrates creating a small AWS host, while Ansible configures Docker on an Ubuntu host. GitHub Actions runs tests, optionally scans with SonarQube, and publishes container images to GHCR on pushes to `main`.

## Run the application

On the EC2 host:

1. Copy `.env.example` to `.env` if you have not already done so.
2. Set strong, private demo passwords in `.env`. Never commit `.env`.
3. Run `sudo docker compose up --build -d`.
4. Open `http://EC2_PUBLIC_IP` and check `sudo docker compose ps`.

Only the web tier should be publicly reachable. Keep PostgreSQL and the API on the private Compose network.

## Monitoring demo

Monitoring is intentionally separate so Prometheus and Grafana do not consume EC2 memory during normal use.

1. Add a strong `GRAFANA_ADMIN_PASSWORD` to the EC2 `.env` file.
2. Start the optional services:

   ```sh
   sudo docker compose -f docker-compose.yml -f docker-compose.monitoring.yml --profile monitoring up -d
   ```

3. Open an SSH tunnel from your computer:

   ```powershell
   ssh -i "$env:USERPROFILE\Downloads\devops-final-project-key.pem" -L 3000:127.0.0.1:3000 ubuntu@EC2_PUBLIC_IP
   ```

4. Open `http://localhost:3000`. Grafana is preconfigured with Prometheus and a Task Tracker dashboard. Both monitoring ports are bound to loopback on EC2, not exposed to the internet.

Stop only the optional services with `sudo docker compose -f docker-compose.yml -f docker-compose.monitoring.yml --profile monitoring stop prometheus grafana`.

## Kubernetes demo

The EC2 demo uses lightweight K3s. Traefik is disabled so it does not conflict with the Compose app on port 80. The local Kustomize overlay uses images already built by Docker Compose:

1. Install K3s from its official installer:

   ```sh
   curl -sfL https://get.k3s.io | sudo env INSTALL_K3S_EXEC="server --disable traefik" sh -
   ```

2. Import the app images into K3s containerd:

   ```sh
   sudo docker save -o /tmp/task-tracker-api.tar devops-final-project-api:latest
   sudo k3s ctr images import /tmp/task-tracker-api.tar
   sudo rm /tmp/task-tracker-api.tar
   sudo docker save -o /tmp/task-tracker-web.tar devops-final-project-web:latest
   sudo k3s ctr images import /tmp/task-tracker-web.tar
   sudo rm /tmp/task-tracker-web.tar
   ```

3. Create the namespace and Kubernetes database secret from the existing private `.env`. The short-lived password file is permission-restricted and removed automatically:

   ```sh
   set -eu
   sudo k3s kubectl create namespace task-tracker --dry-run=client -o yaml | sudo k3s kubectl apply -f -
   umask 077
   secret_file="$(mktemp)"
   trap 'rm -f "$secret_file"' EXIT
   sed -n '/^POSTGRES_PASSWORD=/p' .env > "$secret_file"
   sudo k3s kubectl -n task-tracker create secret generic task-tracker-db --from-env-file="$secret_file" --dry-run=client -o yaml | sudo k3s kubectl apply -f -
   ```

4. Deploy and check the workloads:

   ```sh
   sudo k3s kubectl apply -k k8s
   sudo k3s kubectl -n task-tracker get pods,services
   ```

The frontend is exposed as NodePort `30080`. It is not opened in the EC2 security group; use an SSH tunnel to reach it:

```powershell
ssh -i "$env:USERPROFILE\Downloads\devops-final-project-key.pem" -L 30080:127.0.0.1:30080 ubuntu@EC2_PUBLIC_IP
```

Then open `http://localhost:30080`. Do not expose the database or API services. To use CI-published GHCR images instead, update the image names in `k8s/task-tracker.yml`; private GHCR packages require an image-pull secret.

## Terraform and Ansible

`infra/terraform/` manages the existing EC2 instance and security group; it is configured to import them rather than create another billable instance. The EC2 demo uses Terraform through Docker and its read-only instance role. From the EC2 checkout, copy `terraform.tfvars.example` to `terraform.tfvars`, then set `admin_cidr` to the current SSH-allowed public IP in CIDR notation. In `infra/terraform/`, define this helper and initialize/import both existing resources:

```sh
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
tf() {
  sudo docker run --rm --network host --user "$(id -u):$(id -g)" \
    -v "$PWD":/workspace -w /workspace hashicorp/terraform:1.9.8 "$@"
}
tf init
tf import aws_security_group.task_tracker sg-0fa148656de81ec91
tf import aws_instance.task_tracker i-0e8d33fd094c5a854
tf plan
```

The EC2 instance and security group have `prevent_destroy` safeguards. Review the plan and do not apply if it proposes changes; this configuration is intended to match the live resources without replacing them.

`infra/ansible/` installs and enables Docker and Compose on an Ubuntu host. Copy `inventory.ini.example` to `inventory.ini`, set the host and key path locally, then run:

```sh
ansible-playbook -i inventory.ini playbook.yml
```

Never put private keys, passwords, `.env`, Terraform state, or populated `terraform.tfvars` files in Git.

## GitHub Actions and SonarQube

The workflow in `.github/workflows/ci-cd.yml` runs the backend tests on pull requests and pushes. On pushes to `main`, it also builds and publishes the API and frontend images to GitHub Container Registry (GHCR).

To enable SonarQube analysis, configure repository secrets `SONAR_HOST_URL` and `SONAR_TOKEN` in GitHub. The scan is skipped until both are set. `sonar-project.properties` contains the project analysis settings.

Initialize Git in the project folder, create a GitHub repository, then connect it using that repository's URL:

```sh
git config --global user.name "YOUR_NAME"
git config --global user.email "YOUR_GITHUB_NO_REPLY_EMAIL"
git init
git add .
git commit -m "Initial DevOps task tracker"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```

## Tests

```sh
cd backend
python -m pip install -r requirements-dev.txt
PYTHONPATH=. python -m pytest -q
```

## Viva talking points

- **Three tiers:** Nginx serves the UI, Flask owns API/business logic, and PostgreSQL persists tasks.
- **VCS and CI/CD:** Git history tracks changes; GitHub Actions tests first, then publishes container images.
- **Containers and orchestration:** Docker packages each service; Kubernetes Deployments maintain Pods and Services provide stable networking.
- **IaC and configuration management:** Terraform describes AWS resources; Ansible configures the Ubuntu host.
- **Monitoring:** Prometheus scrapes `/metrics`; Grafana visualizes request counters.
- **Security/quality:** SonarQube scans the backend when configured; secrets stay outside source control, and only the frontend is publicly exposed.
