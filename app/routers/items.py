
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import ItemDB, UserDB
from app.schemas import ItemInput, Item
from app.core.dependencies import get_current_user


router = APIRouter(
    tags=["Items"]
)


# CREATE ITEM
@router.post(
    "/items",
    response_model=Item,
    status_code=201
)
def create_item(
    item_input: ItemInput,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    # Associate the new item with the logged-in user
    item = ItemDB(
        **item_input.model_dump(),
        user_id=current_user.id
    )

    db.add(item)
    db.commit()
    db.refresh(item)

    return item


# READ ALL ITEMS
@router.get(
    "/items",
    response_model=list[Item]
)
def list_items(
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    # Retrieve only items owned by the current user
    items = db.scalars(
        select(ItemDB).where(
            ItemDB.user_id == current_user.id
        )
    ).all()

    return items


# READ ONE ITEM
@router.get(
    "/items/{item_id}",
    response_model=Item
)
def get_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    # Find the item only if it belongs to the current user
    item = db.scalar(
        select(ItemDB).where(
            ItemDB.id == item_id,
            ItemDB.user_id == current_user.id
        )
    )

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Item not found"
        )

    return item


# UPDATE ITEM
@router.put(
    "/items/{item_id}",
    response_model=Item
)
def update_item(
    item_id: int,
    item_input: ItemInput,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    # Find the item only if it belongs to the current user
    item = db.scalar(
        select(ItemDB).where(
            ItemDB.id == item_id,
            ItemDB.user_id == current_user.id
        )
    )

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Item not found"
        )

    item.name = item_input.name
    item.description = item_input.description

    db.commit()
    db.refresh(item)

    return item


# DELETE ITEM
@router.delete(
    "/items/{item_id}",
    status_code=204
)
def delete_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: UserDB = Depends(get_current_user)
):
    # Find the item only if it belongs to the current user
    item = db.scalar(
        select(ItemDB).where(
            ItemDB.id == item_id,
            ItemDB.user_id == current_user.id
        )
    )

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Item not found"
        )

    db.delete(item)
    db.commit()

    return Response(status_code=204)
