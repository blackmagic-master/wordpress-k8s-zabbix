data "aws_ami" "ubuntu" {
  most_recent = true

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-resolute-26.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }

  owners = ["099720109477"]
}

resource "aws_instance" "wordpress_vm" {
  ami             = data.aws_ami.ubuntu.id
  instance_type   = var.instance_type
  subnet_id       = aws_subnet.public.id
  security_groups = [aws_security_group.wordpress_sg.id]
  key_name        = aws_key_pair.wordpress_key.key_name
  user_data       = file("userdata.py")
  root_block_device {
    volume_size = 20
  }
  tags = {
    Name = "wordpress_vm"
  }
}

resource "aws_instance" "zabbix" {
  ami             = data.aws_ami.ubuntu.id
  instance_type   = var.instance_type_zabbix
  subnet_id       = aws_subnet.public.id
  security_groups = [aws_security_group.wordpress_sg.id]
  key_name        = aws_key_pair.wordpress_key.key_name
  user_data       = file("zabbix.py")
  root_block_device {
    volume_size = 10
  }
  tags = {
    Name = "zabbix"
  }
}