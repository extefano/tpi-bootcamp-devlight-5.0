# AMI oficial de Ubuntu 24.04 LTS (Noble) en la región elegida
data "aws_ami" "ubuntu_2404" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

# Security Group: solo 22 (tu IP) y 4000 (Metabase). Puerto 5432 NUNCA se abre.
resource "aws_security_group" "ec2_dw" {
  name        = "${var.project_name}-${var.environment}-dw-metabase-sg"
  description = "SSH restringido y Metabase :4000 publico; Postgres :5432 cerrado"

  ingress {
    description = "SSH restringido"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.allowed_ssh_cidr]
  }

  ingress {
    description = "Metabase Web UI"
    from_port   = 4000
    to_port     = 4000
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    description = "Salida a internet (S3, Docker Hub, apt)"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_instance" "dw_metabase" {
  ami                         = data.aws_ami.ubuntu_2404.id
  instance_type               = var.ec2_instance_type
  key_name                    = var.ec2_key_name
  vpc_security_group_ids      = [aws_security_group.ec2_dw.id]
  iam_instance_profile        = aws_iam_instance_profile.ec2_dw.name
  associate_public_ip_address = true

  root_block_device {
    volume_size           = var.ec2_root_volume_gb
    volume_type           = "gp3"
    encrypted             = true
    delete_on_termination = true
  }

  metadata_options {
    http_endpoint = "enabled"
    http_tokens   = "required" # IMDSv2 obligatorio por seguridad
  }

  user_data = templatefile("${path.module}/user_data.sh.tftpl", {
    swap_gb      = var.create_swap_gb
    git_repo_url = var.git_repo_url
    s3_bucket    = aws_s3_bucket.bronze.bucket
    s3_prefix    = var.s3_prefix
  })

  tags = {
    Name = "${var.project_name}-${var.environment}-dw-metabase"
  }
}
