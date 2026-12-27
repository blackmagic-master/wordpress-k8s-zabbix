# WordPress on Kubernetes with Zabbix monitoring

This repository provisions an AWS environment with Terraform, runs
WordPress and MySQL on a Minikube Kubernetes cluster, and deploys a separate
Zabbix server for monitoring.

## Architecture

- **AWS networking:** Terraform creates a VPC (`10.46.0.0/16` by default), a
  public subnet (`10.46.1.0/24`), an internet gateway, a public route table, and
  security groups.
- **WordPress host:** An Ubuntu 26.04 EC2 instance runs Docker, Minikube,
  `kubectl`, and the WordPress Kubernetes workload. A host-level `socat` proxy
  forwards public HTTP traffic to the WordPress Kubernetes service.
- **WordPress workload:** Kubernetes deploys WordPress and MySQL, with a
  `1 GiB` persistent volume claim for each. The manifests are applied from the
  `kubernetes/` directory using Kustomize.
- **Zabbix host:** A second Ubuntu EC2 instance runs Docker Compose with the
  Zabbix server, web interface, and PostgreSQL database. The WordPress host
  installs Zabbix Agent 2 and configures it to report to the Zabbix host's
  private IP.
- **Terraform state:** The Terraform S3 backend stores state in a pre-existing
  S3 bucket. The bucket itself is not created by this Terraform configuration.

The default instance sizes are `c7i-flex.large` for WordPress/Minikube and
`t3.small` for Zabbix. Region, network ranges, and instance sizes are configurable
in [vars.tf](./vars.tf).

## Deploy with GitHub Actions

The workflow is [`.github/workflows/terraform.yaml`](./.github/workflows/terraform.yaml):

- On a pull request, it checks formatting, initializes and validates Terraform,
  runs a plan, and comments the plan result on the pull request.
- On a push to `master`, it initializes and validates Terraform, then runs
  `terraform apply -auto-approve`.
- It authenticates to AWS using GitHub's OIDC token and an AWS IAM role. Long
  lived AWS access keys are not configured in the workflow.

### One-time AWS and GitHub setup

1. Create an S3 bucket for Terraform state in the AWS account. Enable bucket
   versioning and block public access. Choose a state key, for example
   `wordpress/terraform.tfstate`.
2. Create an IAM role trusted for GitHub Actions OIDC. Restrict its trust policy
   to this GitHub repository and the intended branch or pull request context.
   The template in
   [`policies/terraform-state-access-role.json`](./policies/terraform-state-access-role.json)
   contains placeholders that must be replaced with the AWS account and GitHub
   repository details.
3. Give the role the permissions needed to manage the Terraform resources and
   access the state bucket. The examples in [`policies/`](./policies/) are
   starting points; replace bucket/account placeholders and review the allowed
   actions for your environment.
4. Add these **Actions secrets** to the GitHub repository:

   | Secret | Value |
   | --- | --- |
   | `AWS_ROLE` | ARN of the IAM role for GitHub Actions to assume |
   | `AWS_REGION` | AWS region for the deployment (default: `us-east-1`) |
   | `AWS_BUCKET_NAME` | Name of the pre-created Terraform state bucket |
   | `AWS_BUCKET_KEY_NAME` | Object key for the Terraform state file |

5. Review the security notes below, then push to `master` to deploy. Open a pull
   request first if you want to review the workflow's Terraform plan.

The workflow currently runs Terraform `1.5.0`; the AWS provider constraint is
`~> 5.0`. The formatting step is configured with `continue-on-error`, so a
formatting failure is reported but does not by itself stop the workflow. The
pull-request plan is posted as a comment; review that output for sensitive
values before sharing it with a wider audience.

## Run Terraform manually

Install Terraform, configure AWS credentials with permission to manage the
resources and access the S3 state bucket, then run from the repository root.
Use the same bucket, key, and region values configured for GitHub Actions:

```sh
terraform fmt -check
terraform init \
  -backend-config="bucket=YOUR_STATE_BUCKET" \
  -backend-config="key=YOUR_STATE_KEY" \
  -backend-config="region=us-east-1"
terraform validate
terraform plan
terraform apply
```

Set non-default Terraform variables in an untracked `terraform.tfvars` file or
pass them with `-var`. For example:

```hcl
aws_region        = "us-east-1"
instance_type     = "c7i-flex.large"
instance_type_zabbix = "t3.small"
```

To remove the AWS resources, run `terraform destroy` using the same backend
configuration. The S3 bucket and its state object are not removed by that
command. The current backend configuration does not configure state locking, so
avoid running Terraform operations concurrently against the same state key.

## Ports and access

| Port / protocol | Destination | Intended use and current access |
| --- | --- | --- |
| TCP 22 | WordPress EC2 host | SSH. The current security-group rule allows `0.0.0.0/0`; restrict it before deployment. |
| TCP 80 | WordPress EC2 host | Public HTTP, forwarded by `socat` to the Kubernetes WordPress service. |
| TCP 443 | WordPress EC2 host | Allowed by the security group, but TLS is not configured by the current bootstrap. |
| TCP 80 | Zabbix EC2 host | Public Zabbix web interface over HTTP. |
| TCP 10050-10051 | WordPress and Zabbix hosts | Zabbix agent/server traffic, allowed between the two security groups. |
| TCP 3306 | Kubernetes cluster | MySQL service used internally by WordPress; not exposed as a public EC2 ingress port. |
| TCP 5432 | Zabbix Docker Compose network | PostgreSQL database port; Compose publishes it on the host, but the Zabbix security group does not allow public ingress to it. |

The Zabbix Terraform output currently formats its URL as `https://...`, but the
Compose configuration serves HTTP on port 80 and does not configure TLS. Use
`http://<zabbix-public-ip>/` unless TLS is configured separately.

## Tools and components

- **Infrastructure and provider:** Terraform, AWS Terraform provider, AWS VPC,
  EC2, IAM, and S3.
- **Automation:** GitHub Actions, GitHub OIDC, and AWS
  `configure-aws-credentials`.
- **Instance provisioning:** Ubuntu, Python 3, Docker, Docker Compose, Minikube,
  `kubectl`, and `socat`.
- **Application and monitoring:** Kubernetes, Kustomize, WordPress 6.2.1,
  MySQL 8.0, Zabbix 7.4 Agent 2, Zabbix Server and Web, and PostgreSQL 16.

## Security and operational notes

- The WordPress security group currently opens SSH to the whole internet even
  though `ssh_allowed_cidrs` is declared as a Terraform variable. Restrict the
  actual ingress rule to trusted IP ranges before using this for a real
  deployment.
- The Kubernetes Kustomize configuration currently uses the placeholder
  database password `YOUR_PASSWORD`. This is not a production-ready secret.
  Replace the placeholder mechanism with secure secret injection (for example,
  AWS Secrets Manager) before a real deployment; do not commit real credentials
  to the repository.
- The Zabbix web interface is publicly reachable over HTTP. Add TLS and restrict
  web access if this is exposed beyond a temporary test environment.
- Terraform generates an SSH private key and writes `wordpresskp.pem` locally.
  The file is ignored by Git. When Terraform is run by a GitHub-hosted runner,
  that file remains on the ephemeral runner and is not provided as a workflow
  artifact.
- The Zabbix output URL uses HTTPS although the current web container is
  configured for HTTP; see the port note above.
- The CI workflow automatically applies changes pushed to `master`. Review
  changes and the pull-request plan before merging.

## Author

Szymon G. (GitHub: [@blackmagic-master]
