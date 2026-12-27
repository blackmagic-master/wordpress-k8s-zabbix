output "ec2_instance_id" {
  description = "Use this to reference the launched EC2 instance"
  value       = aws_instance.wordpress_vm.id
}

output "wordpress_public_ip" {
  description = "Public IPv4 address for WordPress HTTP/HTTPS access"
  value       = aws_instance.wordpress_vm.public_ip
}

output "key_pair_name" {
  description = "Use this to reference the key pair"
  value       = aws_key_pair.wordpress_key.key_name
}

output "zabbix_url" {
  description = "URL for Zabbix monitoring interface"
  value = "https://${aws_instance.zabbix.public_ip}"
}