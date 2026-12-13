# Bucket S3 privado para Capa Bronze (~35 MB por snapshot .csv.gz)

resource "aws_s3_bucket" "bronze" {
  bucket        = var.s3_bucket_name
  force_destroy = var.environment != "prod"
}

resource "aws_s3_bucket_public_access_block" "bronze" {
  bucket = aws_s3_bucket.bronze.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "bronze" {
  bucket = aws_s3_bucket.bronze.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "bronze" {
  bucket = aws_s3_bucket.bronze.id

  rule {
    id     = "expire-old-bronze-snapshots"
    status = "Enabled"

    filter {
      prefix = "${trim(var.s3_prefix, "/")}/"
    }

    expiration {
      days = var.s3_expiration_days
    }
  }

  rule {
    id     = "expire-old-silver-snapshots"
    status = "Enabled"

    filter {
      prefix = "silver/"
    }

    expiration {
      days = var.s3_expiration_days
    }
  }

  rule {
    id     = "expire-old-gold-snapshots"
    status = "Enabled"

    filter {
      prefix = "gold/"
    }

    expiration {
      days = var.s3_expiration_days
    }
  }
}
