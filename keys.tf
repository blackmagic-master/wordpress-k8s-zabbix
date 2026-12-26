resource "tls_private_key" "wordpress_key" {
  algorithm = "RSA"
  rsa_bits  = 4096
}

resource "aws_key_pair" "wordpress_key" {
  key_name   = "wordpress-key"
  public_key = tls_private_key.wordpress_key.public_key_openssh
}

resource "local_file" "private_key" {
  content         = tls_private_key.wordpress_key.private_key_pem
  filename        = "wordpresskp.pem"
  file_permission = "0400"
}