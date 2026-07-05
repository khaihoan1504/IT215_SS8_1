    from fastapi import FastAPI, HTTPException, status
    from pydantic import BaseModel, Field
    from typing import Optional
    from enum import Enum

    app = FastAPI()

    carriers = [
        {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
        {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
        {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
    ]

    shipments = [
        {
            "id": 1,
            "carrier_id": 1,
            "order_reference": "ORD-2026-001",
            "total_weight": 4200,
            "dispatch_date": "2026-07-01",
            "shift": "MORNING"
        }
    ]

    class Status(str, Enum):
        ACTIVE = "ACTIVE"
        INACTIVE = "INACTIVE"
        SUSPENDED = "SUSPENDED"

    class Shift(str, Enum):
        MORNING = "MORNING"
        AFTERNOON = "AFTERNOON"
        NIGHT = "NIGHT"

    class AddCarrier(BaseModel):
        id: int
        code: str 
        name: str = Field(min_length=3)
        max_weight_capacity: int = Field(gt=0)
        status: Status = Status.ACTIVE

    class UpdateCarrier(BaseModel):
        code: str 
        name: str = Field(min_length=3)
        max_weight_capacity: int = Field(gt=0)
        status: Status

    class CreateShipment(BaseModel):
        id: int
        carrier_id: int
        order_reference: str
        total_weight: int = Field(gt=0)
        dispatch_date: str
        shift: Shift

    @app.post('/carriers', status_code=status.HTTP_201_CREATED)
    def add_carrier(carrier_data: AddCarrier):
        for c in carriers:
            if c['code'] == carrier_data.code:
                raise HTTPException(
                    status_code= status.HTTP_409_CONFLICT,
                    detail='Code này đã tồn tại trong hệ thống!'
                )
        next_id = max((c['id'] for c in carriers), default=0) + 1
        carrier_data.id = next_id
        carriers.append(carrier_data.model_dump())
        return {
            "message": "Thêm thành công!",
            "data": carrier_data
        }

    @app.get('/carriers/{carrier_id}')
    def get_carrier_by_id(carrier_id: int):
        for c in carriers:
            if c['id'] == carrier_id:
                return c
    
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Carrier not found")

    @app.put('/carriers/{carrier_id}', status_code=status.HTTP_200_OK)
    def update_carrier(carrier_id: int, carrier_data: UpdateCarrier):
        target_carrier = None
        for c in carriers:
            if c['code'] == carrier_data.code and c['id'] != carrier_id:
                raise HTTPException(
                    status_code= status.HTTP_409_CONFLICT,
                    detail='Code này đã tồn tại trong hệ thống!'
                )
            
            if c['id'] == carrier_id:
                target_carrier = c

        if not target_carrier:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm thấy nhà vận chuyển này!"
            )
        target_carrier.update(carrier_data.model_dump())

        return {
            "message": "Cập nhật thành công!",
            "data": target_carrier
        }

    @app.delete('/carriers/{carrier_id}', status_code=status.HTTP_200_OK)
    def delete_carrier_by_id(carrier_id: int):
        target_carrier = next((c for c in carriers if c['id'] == carrier_id), None)
        if not target_carrier:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Không tìm thấy nhà vận chuyển này!'
            )
        carriers.remove(target_carrier)
        return {
            "message": "Xóa thành công!"
        }

    @app.post('/shipments', status_code=status.HTTP_201_CREATED)
    def create_shipment(shipment_data: CreateShipment):
        next_id = max((s['id'] for s in shipments), default=0) + 1
        shipment_data.id = next_id
        if shipment_data.carrier_id not in [c['id'] for c in carriers]:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Không tìm ID của đơn vị vận chuyển này!"
            )
        target_carrier = next((c for c in carriers if c['id'] == shipment_data.carrier_id), None)
        if target_carrier['status'] != "ACTIVE":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Đơn vị vận chuyển này không ở trạng thái Active!"
            )
        if shipment_data.total_weight > target_carrier['max_weight_capacity']:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="Khối lượng chuyến hàng vượt quá năng lực vận chuyển tối đa của đơn vị vận chuyển!"
            )
        for s in shipments:
            if (s['carrier_id'] == shipment_data.carrier_id and 
                s['dispatch_date'] == shipment_data.dispatch_date and 
                s['shift'] == shipment_data.shift):
                
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Trùng ca làm việc trong ngày!"
                )
        shipments.append(shipment_data.model_dump())
        return {
            "message": "Thêm Shipment thành công!",
            "data": shipment_data
        }


    @app.get('/shipments')
    def get_shipments():
        return shipments

    @app.get('/carriers')
    def search_and_filter_carrier(
        keyword: Optional[str] = None,
        status: Optional[Status] = None,
        min_weight: Optional[int] = None
    ):
        lst = carriers.copy()
        if keyword:
            lst = [c for c in lst if keyword.lower() in c['name'].lower() or keyword.lower() in c['code'].lower()]
        if status:
            lst = [c for c in lst if c['status'] == status.value]
        if min_weight:
            lst = [c for c in lst if c['max_weight_capacity'] >= min_weight]

        return lst

