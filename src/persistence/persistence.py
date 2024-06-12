import time
import json
import logging
import aioboto3

class ConcurrentPersistence:
    
    async def persist_request_response(self, data_dict: dict):
        start_time = time.perf_counter()
        request_id = data_dict['requestid']
        transaction_id = data_dict['transactionid']
        data = json.dumps(data_dict)
        logging.info(f"Persisting request response for request id {request_id} and transaction id {transaction_id}")
        session = aioboto3.Session()