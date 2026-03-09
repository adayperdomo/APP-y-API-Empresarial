# api.py
# Lógica HTTP de la API: rutas, validaciones y control de errores
# Licorería & Tabaco Aday

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List

# Importamos funciones que acceden a la base de datos
from db import (
    db_list_products,
    db_get_product,
    db_create_order,
    db_list_orders,
    db_get_order,
    db_update_order_status,
    db_stats_by_category,
    db_stats_by_status,
)

router = APIRouter()

# ---------- MODELOS DE DATOS ----------

class ProductOut(BaseModel):
    id: int
    name: str
    category: str
    brand: str
    price: float
    stock: int

class OrderLineIn(BaseModel):
    product_id: int
    quantity: int = Field(ge=1, description="Cantidad mínima: 1")

class OrderCreate(BaseModel):
    customer_name: str
    customer_email: str
    lines: List[OrderLineIn]

class OrderOut(BaseModel):
    id: int
    customer_name: str
    customer_email: str
    status: str
    total: float

class OrderStatusUpdate(BaseModel):
    status: str = Field(description="Nuevo estado: CREADO, EN_PROCESO, COMPLETADO, CANCELADO")

# ---------- ENDPOINTS DE PRODUCTOS ----------

@router.get(
    "/products",
    response_model=list[ProductOut],
    summary="Listar productos del catálogo",
    tags=["Productos"]
)
def list_products(
    q: Optional[str] = Query(default=None, description="Buscar por nombre"),
    category: Optional[str] = Query(default=None, description="Filtrar por categoría: Licores, Tabaco, Accesorios"),
    brand: Optional[str] = Query(default=None, description="Filtrar por marca"),
    min_price: Optional[float] = Query(default=None, ge=0, description="Precio mínimo"),
    max_price: Optional[float] = Query(default=None, ge=0, description="Precio máximo"),
):
    """
    Devuelve el catálogo completo de productos de Licorería & Tabaco Aday.
    Se puede filtrar por nombre, categoría, marca y rango de precios.
    """
    return db_list_products(
        q=q,
        category=category,
        brand=brand,
        min_price=min_price,
        max_price=max_price
    )

@router.get(
    "/products/{product_id}",
    response_model=ProductOut,
    summary="Obtener un producto por ID",
    tags=["Productos"]
)
def get_product(product_id: int):
    """Devuelve los datos de un producto específico."""
    product = db_get_product(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return product

# ---------- ENDPOINTS DE PEDIDOS ----------

@router.post(
    "/orders",
    response_model=OrderOut,
    status_code=201,
    summary="Crear un nuevo pedido",
    tags=["Pedidos"]
)
def create_order(payload: OrderCreate):
    """
    Crea un nuevo pedido para un cliente.
    Verifica que los productos existan y haya stock disponible.
    """
    if len(payload.lines) == 0:
        raise HTTPException(status_code=400, detail="El pedido debe tener al menos un producto")
    try:
        order = db_create_order(
            customer_name=payload.customer_name,
            customer_email=payload.customer_email,
            lines=payload.lines
        )
        return order
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get(
    "/orders",
    response_model=list[OrderOut],
    summary="Listar pedidos",
    tags=["Pedidos"]
)
def list_orders(
    status: Optional[str] = Query(default=None, description="Filtrar por estado"),
    customer_email: Optional[str] = Query(default=None, description="Filtrar por email del cliente"),
):
    """Devuelve todos los pedidos, con filtros opcionales por estado o cliente."""
    return db_list_orders(status=status, customer_email=customer_email)

@router.get(
    "/orders/{order_id}",
    response_model=OrderOut,
    summary="Obtener un pedido por ID",
    tags=["Pedidos"]
)
def get_order(order_id: int):
    """Devuelve los datos de un pedido específico."""
    order = db_get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return order

@router.patch(
    "/orders/{order_id}/status",
    response_model=OrderOut,
    summary="Actualizar el estado de un pedido",
    tags=["Pedidos"]
)
def update_order_status(order_id: int, payload: OrderStatusUpdate):
    """
    Permite cambiar el estado de un pedido.
    Estados válidos: CREADO, EN_PROCESO, COMPLETADO, CANCELADO
    """
    valid_statuses = ["CREADO", "EN_PROCESO", "COMPLETADO", "CANCELADO"]
    if payload.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Estado no válido. Usa uno de: {', '.join(valid_statuses)}"
        )
    order = db_update_order_status(order_id, payload.status)
    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return order

# ---------- ENDPOINTS DE ESTADÍSTICAS ----------

@router.get(
    "/stats/by-category",
    summary="Estadísticas de productos por categoría",
    tags=["Estadísticas"]
)
def stats_by_category():
    """Devuelve el número de productos agrupados por categoría."""
    return db_stats_by_category()

@router.get(
    "/stats/by-status",
    summary="Estadísticas de pedidos por estado",
    tags=["Estadísticas"]
)
def stats_by_status():
    """Devuelve el número de pedidos agrupados por estado."""
    return db_stats_by_status()