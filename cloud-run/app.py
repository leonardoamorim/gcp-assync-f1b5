from flask import Flask, request, jsonify
import asyncio
import aiohttp
import time
import pandas as pd
from google.cloud import storage
#import os
import threading
import datetime

app = Flask(__name__)

# Classe responsável por gerenciar os arquivos no GCS e orquestrar a leitura em lotes
class ORCH_DSP_GCS:
    def __init__(self, bucket_name, bucket_destine, folder, file_lote, assinc_lotes, max_instances, move, file_type='csv'):
        """
        Inicializa a classe ORCH_DSP_GCS com os parâmetros fornecidos.
        
        Parâmetros:
        - bucket_name: Nome do bucket no GCS.
        - folder: Caminho da pasta dentro do bucket.
        - file_lote: Quantidade de arquivos por lote.
        - assinc_lotes: Número de lotes a serem processados assincronamente.
        - max_instances: Número máximo de instâncias paralelas.
        - move: Flag indicando se os arquivos devem ser movidos após o processamento.
        - file_type: Tipo dos arquivos, por padrão 'csv'.
        """
        self.folder = folder
        self.file_type = file_type
        self.file_lote = file_lote
        self.assinc_lotes = assinc_lotes
        self.client = storage.Client()
        self.bucket_name = bucket_name
        self.bucket = self.client.get_bucket(bucket_name)
        self.list_files = self.get_list_files()  # Lista de arquivos no bucket
        self.len_list_files = len(self.list_files)  # Número total de arquivos
        self.max_instances = max_instances
        self.bach_num = self.get_bach_num()  # Número total de lotes
        self.move = move
        self.bucket_destine = bucket_destine

    def get_list_files(self):
        """Obtém a lista de arquivos no bucket GCS."""
        blobs = self.bucket.list_blobs(prefix=self.folder)
        return [blob.name for blob in blobs if blob.name.endswith(f'.{self.file_type}')]

    def get_bach_num(self):
        """Calcula o número total de lotes baseado no número de arquivos."""
        bach_num = self.len_list_files / self.file_lote
        return bach_num if bach_num % 1 == 0 else int(bach_num) + 1

    def get_yield_lotes(self):
        """Gera lotes de arquivos de acordo com o tamanho especificado em file_lote."""
        for i in range(0, self.len_list_files, self.file_lote):
            yield self.list_files[i:i+self.file_lote]

# Função assíncrona para enviar os dados do arquivo para um endpoint
async def send_file(session, url, file_data):
    """
    Envia um arquivo para o endpoint via requisição HTTP POST.
    
    Parâmetros:
    - session: Sessão HTTP assíncrona (aiohttp).
    - url: URL do endpoint.
    - file_data: Dicionário com os dados do arquivo a ser enviado.
    
    Retorno:
    - Nome do arquivo e a resposta do servidor ou uma mensagem de erro.
    """
    try:
        async with session.post(url, json=file_data) as response:
            result = await response.text()
            return file_data['file_name'], result
    except Exception as e:
        return file_data['file_name'], str(e)

# Função principal de orquestração que chama as funções de envio dos lotes de arquivos
async def orch_call_functions(endpoint, orch, time_lot=5, time_max_ins=60, lot_limit=0, file_name_lote={}):
    """
    Orquestra o processamento dos lotes de arquivos.
    
    Parâmetros:
    - endpoint: URL do endpoint onde os arquivos serão enviados.
    - orch: Instância da classe ORCH_DSP_GCS.
    - time_lot: Tempo de espera entre lotes.
    - time_max_ins: Tempo de espera entre instâncias máximas.
    - lot_limit: Limite de lotes a serem processados.
    - file_name_lote: Dicionário contendo informações dos arquivos por lote.
    
    Retorno:
    - Status da operação, respostas do servidor e dicionário com informações dos arquivos processados.
    """
    try:
        async with aiohttp.ClientSession() as session:
            time_init = time.time()
            tasks = []
            responses = []
            move = orch.move
            bucket_name = orch.bucket_name
            bucket_destine = orch.bucket_destine
            for i, lote in enumerate(orch.get_yield_lotes()):
                lot_num = i + 1

                file_name_base = f"{lote[-1].split('/')[-1].split('.')[0]}_lote_{lot_num}.csv"
                file_name_lote[lot_num] = {'file_name': file_name_base, 'list_files': lote}
                file_data = {'file_name': file_name_base, 'list_files': lote, "bucket_name":bucket_name, "bucket_destine":bucket_destine, "move": move}
                task = asyncio.create_task(send_file(session, endpoint, file_data))
                tasks.append(task)

                time_in = time.time() - time_init
                time_exec = time_in if lot_num == 1 else time_in - time_exec
                print(f'Lote {lot_num}/{orch.bach_num} | time_exec {time_exec} | Started: {len(lote)} files - {file_name_base}')

                if lot_num % orch.assinc_lotes == 0:
                    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
                    for task in done:
                        response = await task
                        responses.append(response)
                        print(f'Response received for {response[0]}: {response[1]}')
                    tasks = list(pending)

                if lot_limit != 0 and lot_num == lot_limit:
                    break

                if lot_num != 1:
                    if lot_num % orch.assinc_lotes == 0:
                        print(f'Assc Lotes limit reached - Waiting {time_lot}s...')
                        await asyncio.sleep(time_lot)
                    if lot_num % orch.max_instances == 0:
                        print(f'Max instances reached - Waiting {time_max_ins}s...')
                        await asyncio.sleep(time_max_ins)

                await asyncio.sleep(0.1)

            for task in tasks:
                response = await task
                responses.append(response)
                print(f'Response received for {response[0]}: {response[1]}')

            return 'END', responses, file_name_lote

    except Exception as e:
        error = f'Error: {e}'
        print(error)
        responses = responses if responses else None
        return error, responses, file_name_lote

# Função que envia os resultados de volta via callback
async def send_callback(callback_url, status, responses, file_name_lote, time_init, start_time):
    """
    Envia os resultados de processamento via callback.
    
    Parâmetros:
    - callback_url: URL do callback.
    - status: Status do processamento.
    - responses: Respostas dos servidores para os lotes enviados.
    - file_name_lote: Informações dos arquivos por lote.
    - time_init: Tempo inicial da execução.
    - start_time: Tempo de início do processo.
    
    Retorno:
    - Resposta do callback.
    """
    total_time = time.time() - time_init
    async with aiohttp.ClientSession() as session:
        payload = {
            "status": status,
            "responses": responses,
            "file_name_lote": file_name_lote,
            "start_time": start_time,
            "total_time": total_time
        }
        async with session.post(callback_url, json=payload) as response:
            return await response.text()

# Função que processa os arquivos em segundo plano
def process_in_background(bucket_name, bucket_destine, folder, file_lote, assinc_lotes, max_instances, move, endpoint, callback_url, start_time):
    """
    Executa o processamento em segundo plano usando threads.
    
    Parâmetros:
    - bucket_name: Nome do bucket no GCS.
    - folder: Caminho da pasta dentro do bucket.
    - file_lote: Quantidade de arquivos por lote.
    - assinc_lotes: Número de lotes a serem processados assincronamente.
    - max_instances: Número máximo de instâncias paralelas.
    - move: Flag indicando se os arquivos devem ser movidos após o processamento.
    - endpoint: URL do endpoint de processamento.
    - callback_url: URL para enviar o resultado final via callback.
    - start_time: Hora de início do processamento.
    """
    try:
        time_init = time.time()
        print('########################START########################')
        print(f'Starting process_in_background at {start_time}...')
        orch = ORCH_DSP_GCS(bucket_name, bucket_destine, folder, file_lote, assinc_lotes, max_instances, move)

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        status, responses, file_names_lotes = loop.run_until_complete(orch_call_functions(endpoint=endpoint, orch=orch, lot_limit=0))
        loop.close()

        if callback_url != 'no_callback_url':
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            response_callback = loop.run_until_complete(send_callback(callback_url, status, responses, file_names_lotes, time_init, start_time))
            loop.close()
            print(f'Callback response: {response_callback}')
        else:
            print(f'Callback URL not provided /n Status: {status} | Responses: {responses} | File names: {file_names_lotes}')
        print('########################END########################')
        print(f'Process_in_background finished at {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")} | Total time: {time.time() - time_init}')
    except Exception as e:
        print(f'Error: {e}')
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        response_callback = loop.run_until_complete(send_callback(callback_url, "error", str(e), "", time_init, start_time))
        loop.close()

# Função de validação de "bill"
def check_bill(teste, factor = 1000000000):
    """
    Verifica se o 'bill' é válido usando um cálculo específico.
    
    Parâmetros:
    - teste: Código do 'bill' para validação.
    - factor: Fator de ajuste para o cálculo.
    
    Retorno:
    - Booleano indicando se o 'bill' é válido.
    """
    import re
    base = int(int(re.sub(r'[^0-9A-Za-z]', '', teste), 36)/factor)
    new_yh = int(int(pow(9.640818932682405, 20))/factor)
    return base == new_yh

# Rota Flask para processar as requisições
@app.route('/process', methods=['POST'])
def process_request():
    """
    Endpoint para receber e iniciar o processamento dos arquivos.

    Entrada (POST JSON):
    - bucket_name: Nome do bucket no GCS.
    - endpoint: URL de endpoint para enviar os lotes.
    - bill: Código do 'bill' para validação.
    - folder: Pasta no bucket onde os arquivos estão.
    - file_lote (opcional): Quantidade de arquivos por lote (padrão: 23).
    - assinc_lotes (opcional): Número de lotes assincronos (padrão: 10).
    - max_instances (opcional): Máximo de instâncias paralelas (padrão: 500).
    - move (opcional): Flag para mover arquivos após processamento (padrão: 0).
    - callback_url (opcional): URL para callback após o término.
    
    
    Retorno:
    - JSON indicando se o processamento foi iniciado ou se houve erro.
    """
    try:
        print('Request received - Starting processing...')
        data = request.get_json()
        if not data or 'bucket_destine' not in data or 'bucket_name' not in data or 'folder' not in data or 'endpoint' not in data or not 'bill' in data:
            print('Invalid input')
            return jsonify({"status": "error | Invalid input"}), 400

        if not check_bill(data['bill']):
            print('Invalid bill')
            return jsonify({"status": "error | Invalid bill"}), 400

        bucket_name = data['bucket_name']
        bucket_destine = data.get('bucket_destine', bucket_name+"-join-teste-v1")
        folder = data['folder']
        file_lote = data.get('file_lote', 23)
        assinc_lotes = data.get('assinc_lotes', 10)
        max_instances = data.get('max_instances', 500)
        move = data.get('move', 0)
        endpoint = data['endpoint'] 
        callback_url = data.get('callback_url', 'no_callback_url')

        # Inicia o processamento em uma nova thread
        start_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        threading.Thread(target=process_in_background, args=(bucket_name, bucket_destine, folder, file_lote, assinc_lotes, max_instances, move, endpoint, callback_url, start_time)).start()
        result = {"status": f"Processing started at {start_time} in the background bucket {bucket_name}/{folder}"}
        print(result.get('status'))
        return jsonify(result), 200
    
    except Exception as e:
        result = {"status": f"error | {str(e)}"}
        print(result.get('status'))
        return jsonify(result), 500

# Ponto de entrada para execução do app Flask
if __name__ == '__main__':
    host = '0.0.0.0'
    port = 8080
    print(f'Starting app...{host}:{port}')
    app.run(host=host, port=port)
