import uuid
from datetime import datetime, timezone
from src.utils.payloadschema import Payload
from src.controllers.gatewayconfig import GatewayConfig

class PayloadProcessor:
    @staticmethod
    def process(payload: Payload):
        request_body = payload.requestbody
        transaction_id = uuid.uuid4()
        transaction_start_date = datetime.now(timezone.utc)
        meta_dict = {
            "transactionid": str(transaction_id),
            "transactionstartdate": transaction_start_date,
            "requestid":payload.requestid,
            "requestdatetime":payload.requestdatetime,
            "appid": payload.appid,
            "provider": payload.provider,
            "costcenter": payload.costcenter,
            "userid": payload.userid,
            "requestbody": payload.requestbody
        }
        return request_body, transaction_start_date, meta_dict