#!/bin/bash
###########################################################################

# Definindo o caminho para o arquivo de configuração
CONFIG_FILE="$(dirname "$0")/config.json"

# Verificar se o arquivo de configuração existe
if [ ! -f "$CONFIG_FILE" ]; then
    echo "Erro: Arquivo config.json não encontrado!"
    exit 1
fi

# Carregando variáveis do arquivo JSON
GCP_PROJECT=$(jq -r '.GCP_PROJECT' "$CONFIG_FILE")
REGION=$(jq -r '.REGION' "$CONFIG_FILE")
FUNCTION_NAME_1=$(jq -r '.FUNCTION_NAME_1' "$CONFIG_FILE")
FUNCTION_NAME_2=$(jq -r '.FUNCTION_NAME_2' "$CONFIG_FILE")
CALLBACK_NAME=$(jq -r '.CALLBACK_NAME' "$CONFIG_FILE")
IMAGE_NAME=$(jq -r '.IMAGE_NAME' "$CONFIG_FILE")
BUCKET_NAME=$(jq -r '.BUCKET_NAME' "$CONFIG_FILE")

# Verificando se as variáveis foram carregadas corretamente
if [ -z "$GCP_PROJECT" ] || [ -z "$REGION" ] || [ -z "$FUNCTION_NAME_1" ] || [ -z "$FUNCTION_NAME_2" ] || [ -z "$IMAGE_NAME" ] || [ -z "$BUCKET_NAME" ]; then
    echo "Erro: Variáveis de configuração não foram carregadas corretamente!"
    echo "GCP_PROJECT: $GCP_PROJECT"
    echo "REGION: $REGION"
    echo "FUNCTION_NAME_1: $FUNCTION_NAME_1"
    echo "FUNCTION_NAME_2: $FUNCTION_NAME_2"
    echo "CALLBACK_NAME: $CALLBACK_NAME"
    echo "IMAGE_NAME: $IMAGE_NAME"
    exit 1
fi

###########################################################################

# Função para verificar o status do último comando executado
check_status() {
  if [ $? -eq 0 ]; then
    echo "Success: $1"
  else
    echo "Failed: $1"
    exit 1
  fi
}

# Função para verificar se uma função Cloud Function existe
function_exists() {
  local function_name=$1
  if [ -z "$function_name" ]; then
    echo "Erro: Nome da função está vazio."
    return 1
  fi
  gcloud functions describe "$function_name" --region "$REGION" &> /dev/null
}

# Função para verificar se um serviço Cloud Run existe
service_exists() {
  local service_name=$1
  if [ -z "$service_name" ]; then
    echo "Erro: Nome do serviço está vazio."
    return 1
  fi
  gcloud run services describe "$service_name" --region "$REGION" &> /dev/null
}

# Função para verificar se uma imagem Docker existe no Container Registry
image_exists() {
  local image_name=$1
  if [ -z "$image_name" ]; then
    echo "Erro: Nome da imagem está vazio."
    return 1
  fi
  gcloud container images describe "gcr.io/$GCP_PROJECT/$image_name" &> /dev/null
}

# Função para deletar uma função Cloud Function, se existir
delete_cloud_function() {
  local function_name=$1
  if function_exists "$function_name"; then
    echo "Função Cloud Function $function_name encontrada. Removendo..."
    gcloud functions delete "$function_name" --region "$REGION" --quiet
    check_status "Função $function_name removida com sucesso."
  else
    echo "Função Cloud Function $function_name já foi removida ou não existe. Nenhuma ação necessária."
  fi
}

# Função para deletar um serviço Cloud Run, se existir
delete_cloud_run_service() {
  local service_name=$1
  if service_exists "$service_name"; then
    echo "Serviço Cloud Run $service_name encontrado. Removendo..."
    gcloud run services delete "$service_name" --region "$REGION" --quiet
    check_status "Serviço Cloud Run $service_name removido com sucesso."
  else
    echo "Serviço Cloud Run $service_name já foi removido ou não existe. Nenhuma ação necessária."
  fi
}

# Função para deletar uma imagem Docker no Container Registry, se existir
delete_container_image() {
  local image_name=$1
  if image_exists "$image_name"; then
    echo "Imagem Docker $image_name encontrada no Container Registry. Removendo..."
    gcloud container images delete "gcr.io/$GCP_PROJECT/$image_name" --force-delete-tags --quiet
    check_status "Imagem $image_name removida do Container Registry."
  else
    echo "Imagem Docker $image_name já foi removida ou não existe. Nenhuma ação necessária."
  fi
}

# Função para verificar se um bucket existe no GCP
check_bucket_exists() {
  local bucket=$1
  gsutil ls -b gs://"$bucket" &> /dev/null
}

# Função para deletar um bucket no GCP
delete_bucket() {
  local bucket=$1
  if check_bucket_exists "$bucket"; then
    echo "Bucket $bucket encontrado. Removendo..."
    gsutil rm -r gs://"$bucket"
    check_status "Bucket $bucket removido com sucesso."
  else
    echo "Bucket $bucket já foi removido ou não existe. Nenhuma ação necessária."
  fi
}

###########################################################################

# Iniciando o processo de desinstalação
echo "###########################################################################"
echo "Iniciando a verificação e desinstalação dos recursos no GCP..."
echo "---------------------------------------------------------------------------"
# Removendo funções Cloud Functions, se existirem
delete_cloud_function "$FUNCTION_NAME_1"
echo "---------------------------------------------------------------------------"
delete_cloud_function "$FUNCTION_NAME_2"
echo "---------------------------------------------------------------------------"
delete_cloud_function "$CALLBACK_NAME"
echo "---------------------------------------------------------------------------"
# Removendo o serviço Cloud Run, se existir
delete_cloud_run_service "$IMAGE_NAME"
echo "---------------------------------------------------------------------------"
# Removendo a imagem Docker no Container Registry, se existir
delete_container_image "$IMAGE_NAME"

echo "Processo de desinstalação concluído com sucesso!"
echo "###########################################################################"
