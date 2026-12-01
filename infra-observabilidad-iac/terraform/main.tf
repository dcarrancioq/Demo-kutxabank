terraform {
  required_version = ">= 1.6.0"
}

# Infraestructura híbrida: Cloud VPC + enlace directo a Mainframe z/OS on-premise
resource "cloud_vpc" "banking_hybrid_vpc" {
  name       = "banking-prod-vpc"
  cidr_block = "10.40.0.0/16"
}

resource "cloud_direct_connect" "mainframe_bridge" {
  name        = "dx-to-mainframe-zos"
  destination = "core-bancario-cobol.mainframe.internal"
  bandwidth   = "10Gbps"
}

# IMPERFECCION DE SEGURIDAD: bucket de staging de datos sin cifrado KMS obligatorio y acceso público mal restringido
resource "cloud_storage_bucket" "lakehouse_raw_landing" {
  name              = "bank-lakehouse-raw-landing"
  public_access     = true
  encryption_at_rest = false
}
