output "server_ip" {
  description = "Public IP of the TraceLink server"
  value       = digitalocean_droplet.app.ipv4_address
}

output "ssh_command" {
  value = "ssh deploy@${digitalocean_droplet.app.ipv4_address}"
}
