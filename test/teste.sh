#!/bin/bash
curl -X POST https://... -H "Content-Type: application/json" -d '{
    "bucket_name": "",
    "bucket_destine": "",
    "folder": "",
    "file_lote": 10,
    "assinc_lotes": 5,
    "max_instances": 400,
    "move": 1,
    "endpoint": "",
    "callback_url": ""
}'
