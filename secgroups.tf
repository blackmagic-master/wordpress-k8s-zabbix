resource "aws_security_group" "wordpress_sg" {
  name        = "${var.project_name}-sg"
  description = "Allow SSH and HTTP/HTTPS access to the wordpress server"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name = "${var.project_name}-sg"
  }
}

resource "aws_security_group" "zabbix_sg" {
  name        = "${var.project_name}-zabbix-sg"
  description = "Allow SSH and HTTP/HTTPS access to the zabbix server"
  vpc_id      = aws_vpc.main.id

  tags = {
    Name = "${var.project_name}-zabbix-sg"
  }
}

resource "aws_vpc_security_group_ingress_rule" "ssh" {
  for_each = toset(var.ssh_allowed_cidrs)

  security_group_id = aws_security_group.wordpress_sg.id
  description       = "SSH"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 22
  to_port           = 22
}

resource "aws_vpc_security_group_ingress_rule" "web" {
  for_each = toset(["80", "443"])
  security_group_id = aws_security_group.wordpress_sg.id
  description       = "HTTP/HTTPS"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = tonumber(each.value)
  to_port           = tonumber(each.value)
}

resource "aws_vpc_security_group_egress_rule" "all_out" {
  security_group_id = aws_security_group.wordpress_sg.id
  description       = "Allow all outbound traffic"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

resource "aws_vpc_security_group_egress_rule" "all_out_zabbix" {
  security_group_id = aws_security_group.zabbix_sg.id
  description       = "Allow all outbound traffic"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
}

resource "aws_vpc_security_group_ingress_rule" "zabbix_web" {
  security_group_id = aws_security_group.zabbix_sg.id
  description       = "HTTP"
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}

resource "aws_vpc_security_group_ingress_rule" "zabbix_port" {
  security_group_id = aws_security_group.zabbix_sg.id
  description       = "Zabbix"
  referenced_security_group_id = aws_security_group.wordpress_sg.id
  ip_protocol       = "tcp"
  from_port         = 10050
  to_port           = 10051
}

resource "aws_vpc_security_group_ingress_rule" "zabbix_port_2" {
  security_group_id = aws_security_group.wordpress_sg.id
  description       = "Zabbix"
  referenced_security_group_id = aws_security_group.zabbix_sg.id
  ip_protocol       = "tcp"
  from_port         = 10050
  to_port           = 10051
}