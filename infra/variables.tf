variable "do_token" {
  description = "DigitalOcean API token"
  type        = string
  sensitive   = true          # hidden in CLI output / logs
}

variable "ssh_public_key_path" {
  description = "Path to your SSH public key"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}

variable "region" {
  type    = string
  default = "fra1"            # Frankfurt (close to KSA/PK)
}

variable "droplet_size" {
  type    = string
  default = "s-1vcpu-1gb"     # smallest; bump for real load
}
