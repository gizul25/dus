logger = logging.getLogger(__name__)
router = APIRouter(
    prefix="/timer",
    dependencies=[Depends(get_service)],
    responses={404: {"description": "Not found"}},
)

# REST requests are distributed in unspecified manner by the load balancer, and IDs are meant for specific timer service instances. So, send any requests to Kafka where specific timer services can pick them up. Ideally, services would send their timer requests to Kafka, but REST APIs are provided for convenience.
# Issue: If Kafka partitioning mismatches partitioning in timer instance itself.

@router.get("/{id}", response_model=Timer)
async def get_timer(request: Request) -> Timer:
    return tracker.profile

@router.post("/", response_model=Timer)
async def create_timer(request: Request) -> Timer:
    return 

@router.delete("/{id}", response_model=Timer)
async def delete_timer(request: Request, response: Response):
    col = request.app.db.timers
    delete_result = col.delete_one({"_id": id})

    if delete_result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Timer with ID {id} not found")
    
    response.status_code = status.HTTP_204_NO_CONTENT
    return response