terraform {
  required_version = ">= 1.5.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.80"
    }
  }
  backend "azurerm" {
    resource_group_name  = "opus-banbury-tfstate-rg"
    storage_account_name = "opusbanurytfstate"
    container_name       = "tfstate"
    key                  = "opus-banbury.terraform.tfstate"
  }
}

provider "azurerm" {
  features {
    key_vault {
      purge_soft_delete_on_destroy    = true
      recover_soft_deleted_key_vaults = true
    }
  }
}

data "azurerm_client_config" "current" {}

# Resource Group
resource "azurerm_resource_group" "main" {
  name     = "opus-banbury-${var.environment}-rg"
  location = var.location

  tags = {
    environment = var.environment
    project     = "opus-banbury-cicd-poc"
    managed_by  = "terraform"
  }
}

# Azure Container Registry
resource "azurerm_container_registry" "main" {
  name                = var.acr_name
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "Standard"
  admin_enabled       = false

  tags = {
    environment = var.environment
    project     = "opus-banbury-cicd-poc"
  }
}

# App Service Plan
resource "azurerm_service_plan" "main" {
  name                = "${var.app_service_name}-plan"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  os_type             = "Linux"
  sku_name            = "B2"

  tags = {
    environment = var.environment
    project     = "opus-banbury-cicd-poc"
  }
}

# Azure App Service (Linux Web App)
resource "azurerm_linux_web_app" "main" {
  name                = var.app_service_name
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_service_plan.main.location
  service_plan_id     = azurerm_service_plan.main.id

  identity {
    type = "SystemAssigned"
  }

  site_config {
    always_on = true

    application_stack {
      docker_image_name        = "${var.acr_name}.azurecr.io/opus-banbury-api:latest"
      docker_registry_url      = "https://${var.acr_name}.azurecr.io"
    }

    health_check_path = "/health"
  }

  app_settings = {
    "WEBSITES_ENABLE_APP_SERVICE_STORAGE" = "false"
    "DOCKER_REGISTRY_SERVER_URL"          = "https://${var.acr_name}.azurecr.io"
    "ASPNETCORE_ENVIRONMENT"              = var.environment
    "KEY_VAULT_URI"                        = azurerm_key_vault.main.vault_uri
  }

  tags = {
    environment = var.environment
    project     = "opus-banbury-cicd-poc"
  }
}

# Key Vault
resource "azurerm_key_vault" "main" {
  name                       = var.key_vault_name
  location                   = azurerm_resource_group.main.location
  resource_group_name        = azurerm_resource_group.main.name
  tenant_id                  = data.azurerm_client_config.current.tenant_id
  sku_name                   = "standard"
  soft_delete_retention_days = 7
  purge_protection_enabled   = false

  access_policy {
    tenant_id = data.azurerm_client_config.current.tenant_id
    object_id = data.azurerm_client_config.current.object_id

    key_permissions = [
      "Get", "List", "Create", "Delete", "Update"
    ]
    secret_permissions = [
      "Get", "List", "Set", "Delete"
    ]
  }

  tags = {
    environment = var.environment
    project     = "opus-banbury-cicd-poc"
  }
}

# Grant App Service access to Key Vault
resource "azurerm_key_vault_access_policy" "app_service" {
  key_vault_id = azurerm_key_vault.main.id
  tenant_id    = data.azurerm_client_config.current.tenant_id
  object_id    = azurerm_linux_web_app.main.identity[0].principal_id

  secret_permissions = [
    "Get", "List"
  ]
}

# ACR role assignment for App Service
resource "azurerm_role_assignment" "app_service_acr_pull" {
  scope                = azurerm_container_registry.main.id
  role_definition_name = "AcrPull"
  principal_id         = azurerm_linux_web_app.main.identity[0].principal_id
}

# Azure Functions App Service Plan (Consumption)
resource "azurerm_service_plan" "functions" {
  name                = "${var.app_service_name}-functions-plan"
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  os_type             = "Linux"
  sku_name            = "Y1"
}

# Storage Account for Azure Functions
resource "azurerm_storage_account" "functions" {
  name                     = "${replace(var.app_service_name, "-", "")}funcstor"
  resource_group_name      = azurerm_resource_group.main.name
  location                 = azurerm_resource_group.main.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
}
