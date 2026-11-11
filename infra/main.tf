# =========================================================================
# Infrastructure as Code (Terraform) - TraceLink server.
#
# Instead of clicking in a dashboard and SSHing to install things by hand,
# we DECLARE the infrastructure here. `terraform apply` creates it; it is
# reproducible, version-controlled, and `terraform destroy` removes it all.
#
# This example targets DigitalOcean (the most common Terraform tutorial cloud).
# Hostinger has no official Terraform provider - if you stay on Hostinger,
# read this to learn the concepts; the cloud-init script below is reusable
# anywhere to turn a fresh Ubuntu box into a Docker host.
# =========================================================================

terraform {
  required_version = ">= 1.6"
  required_providers {
    digitalocean = {
      source  = "digitalocean/digitalocean"
      version = "~> 2.43"
    }
  }
}

provider "digitalocean" {
  token = var.do_token   # never hardcode; passed via variable / env
}

# SSH key registered with the cloud so we can log into the server.
resource "digitalocean_ssh_key" "deploy" {
  name       = "tracelink-deploy"
  public_key = file(var.ssh_public_key_path)
}

# The server (a "droplet" = a VPS).
resource "digitalocean_droplet" "app" {
  name     = "tracelink"
  region   = var.region
  size     = var.droplet_size
  image    = "ubuntu-24-04-x64"
  ssh_keys = [digitalocean_ssh_key.deploy.fingerprint]

  # cloud-init: runs ONCE on first boot to install Docker. This replaces the
  # manual "apt install" steps from Phase 1.
  user_data = <<-EOT
    #!/bin/bash
    set -e
    curl -fsSL https://get.docker.com | sh
    useradd -m -s /bin/bash deploy || true
    usermod -aG docker,sudo deploy
    mkdir -p /home/deploy/.ssh
    cp /root/.ssh/authorized_keys /home/deploy/.ssh/authorized_keys
    chown -R deploy:deploy /home/deploy/.ssh
    chmod 700 /home/deploy/.ssh && chmod 600 /home/deploy/.ssh/authorized_keys
  EOT
}

# Cloud firewall = the ufw rules from Phase 1, but declared as code.
resource "digitalocean_firewall" "app" {
  name        = "tracelink-fw"
  droplet_ids = [digitalocean_droplet.app.id]

  inbound_rule {
    protocol         = "tcp"
    port_range       = "22"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }
  inbound_rule {
    protocol         = "tcp"
    port_range       = "80"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }
  inbound_rule {
    protocol         = "tcp"
    port_range       = "443"
    source_addresses = ["0.0.0.0/0", "::/0"]
  }
  outbound_rule {
    protocol              = "tcp"
    port_range            = "1-65535"
    destination_addresses = ["0.0.0.0/0", "::/0"]
  }
  outbound_rule {
    protocol              = "udp"
    port_range            = "1-65535"
    destination_addresses = ["0.0.0.0/0", "::/0"]
  }
}
