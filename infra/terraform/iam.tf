# ==============================================================================
# IAM Role mínimo para AWS Lambda (escritura en S3 Bronze + logs CloudWatch)
# ==============================================================================

data "aws_iam_policy_document" "lambda_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "lambda_bronze" {
  name               = "${var.project_name}-${var.environment}-lambda-bronze-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume.json
}

resource "aws_iam_role_policy_attachment" "lambda_logs" {
  role       = aws_iam_role.lambda_bronze.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

data "aws_iam_policy_document" "lambda_s3_write" {
  statement {
    sid       = "ListBronzeBucket"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.bronze.arn]
  }
  statement {
    sid       = "WriteBronzeObjects"
    actions   = ["s3:PutObject"]
    resources = ["${aws_s3_bucket.bronze.arn}/${trim(var.s3_prefix, "/")}/*"]
  }
}

resource "aws_iam_role_policy" "lambda_s3_write" {
  name   = "OlistBronzeS3WritePolicy"
  role   = aws_iam_role.lambda_bronze.id
  policy = data.aws_iam_policy_document.lambda_s3_write.json
}

# ==============================================================================
# IAM Role + Instance Profile mínimo para AWS EC2 (solo lectura desde S3 Bronze)
# ==============================================================================

data "aws_iam_policy_document" "ec2_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "ec2_dw" {
  name               = "${var.project_name}-${var.environment}-ec2-dw-role"
  assume_role_policy = data.aws_iam_policy_document.ec2_assume.json
}

data "aws_iam_policy_document" "ec2_s3_read" {
  statement {
    sid       = "ListBronzeBucket"
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.bronze.arn]
  }
  statement {
    sid       = "ReadBronzeObjects"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.bronze.arn}/${trim(var.s3_prefix, "/")}/*"]
  }
  statement {
    sid     = "ReadWriteSilverGoldObjects"
    actions = ["s3:GetObject", "s3:PutObject"]
    resources = [
      "${aws_s3_bucket.bronze.arn}/silver/*",
      "${aws_s3_bucket.bronze.arn}/gold/*",
    ]
  }
}

resource "aws_iam_role_policy" "ec2_s3_read" {
  name   = "OlistBronzeS3ReadPolicy"
  role   = aws_iam_role.ec2_dw.id
  policy = data.aws_iam_policy_document.ec2_s3_read.json
}

data "aws_iam_policy_document" "ec2_transcribe_stream" {
  statement {
    sid       = "TranscribeStreamingAsistenteIA"
    actions   = ["transcribe:StartStreamTranscription"]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "ec2_transcribe_stream" {
  name   = "OlistTranscribeStreamPolicy"
  role   = aws_iam_role.ec2_dw.id
  policy = data.aws_iam_policy_document.ec2_transcribe_stream.json
}

resource "aws_iam_instance_profile" "ec2_dw" {
  name = "${var.project_name}-${var.environment}-ec2-dw-profile"
  role = aws_iam_role.ec2_dw.name
}
