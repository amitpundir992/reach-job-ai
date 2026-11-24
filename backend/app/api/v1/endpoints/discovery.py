"""Discovery endpoints."""

import math
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_active_user
from app.core.logging import get_logger
from app.db.session import get_db
from app.models.user import User
from app.repositories.company_repository import DiscoveryRunRepository
from app.schemas.company import (
    DiscoveryRunListResponse,
    DiscoveryRunResponse,
    DiscoverySearchRequest,
)
from app.services.discovery_service import DiscoveryService

logger = get_logger(__name__)
router = APIRouter()


@router.post("/search", response_model=DiscoveryRunResponse, status_code=status.HTTP_202_ACCEPTED)
async def execute_discovery_search(
    search_request: DiscoverySearchRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """
    Execute a company discovery search.

    Args:
        search_request: Discovery search parameters
        current_user: Current authenticated user
        db: Database session

    Returns:
        Discovery run information
    """
    try:
        discovery_service = DiscoveryService(db)

        # Execute discovery asynchronously
        run_id = await discovery_service.execute_discovery(current_user.id, search_request)

        # Get the run to return
        run_repo = DiscoveryRunRepository(db)
        run = run_repo.get_by_id(run_id, current_user.id)

        if not run:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Discovery run not found",
            )

        logger.info(f"Discovery search initiated: run_id={run_id}, user={current_user.email}")
        return DiscoveryRunResponse.model_validate(run)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Discovery search error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Discovery search failed: {str(e)}",
        )


@router.get("/runs", response_model=DiscoveryRunListResponse)
def list_discovery_runs(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    provider: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
):
    """
    List discovery runs for the current user.

    Args:
        current_user: Current authenticated user
        db: Database session
        page: Page number
        page_size: Items per page
        provider: Filter by provider
        status: Filter by status

    Returns:
        Paginated list of discovery runs
    """
    try:
        run_repo = DiscoveryRunRepository(db)
        skip = (page - 1) * page_size

        runs, total = run_repo.list_runs(
            user_id=current_user.id,
            skip=skip,
            limit=page_size,
            provider=provider,
            status=status,
        )

        total_pages = math.ceil(total / page_size) if total > 0 else 1

        return DiscoveryRunListResponse(
            items=[DiscoveryRunResponse.model_validate(run) for run in runs],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    except Exception as e:
        logger.error(f"List discovery runs error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list discovery runs",
        )


@router.get("/runs/{run_id}", response_model=DiscoveryRunResponse)
def get_discovery_run(
    run_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """
    Get a specific discovery run.

    Args:
        run_id: Discovery run ID
        current_user: Current authenticated user
        db: Database session

    Returns:
        Discovery run information
    """
    try:
        import uuid as uuid_module

        run_uuid = uuid_module.UUID(run_id)
        run_repo = DiscoveryRunRepository(db)
        run = run_repo.get_by_id(run_uuid, current_user.id)

        if not run:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Discovery run not found",
            )

        return DiscoveryRunResponse.model_validate(run)

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid run ID format",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get discovery run error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get discovery run",
        )
