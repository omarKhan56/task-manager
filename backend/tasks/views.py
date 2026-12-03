from mongoengine.errors import DoesNotExist, MongoEngineException, ValidationError
from pymongo.errors import PyMongoError
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import STATUS_CHOICES, Task, utcnow
from .serializers import TaskCreateSerializer, TaskUpdateSerializer

DB_ERROR = {"detail": "Could not reach the database. Please try again."}

# mongoengine wraps most problems, but a cluster it cannot reach surfaces as a
# raw pymongo error (ServerSelectionTimeoutError), so catch both.
DB_ERRORS = (MongoEngineException, PyMongoError)

def get_owned_task(task_id, user):
    """
    Fetch a task that belongs to `user`.
    Filtering by owner (instead of fetching then comparing) means one user can
    never even see that another user's task id exists - they just get a 404.
    """
    return Task.objects.get(id=task_id, owner=user)


@api_view(["GET", "POST"])
def task_list(request):
    if request.method == "GET":
        status_filter = request.query_params.get("status", "all").lower()
        if status_filter not in ("all",) + STATUS_CHOICES:
            return Response(
                {"detail": "status must be one of: all, pending, completed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            query = Task.objects(owner=request.user)
            if status_filter != "all":
                query = query.filter(status=status_filter)
            tasks = [task.to_dict() for task in query.order_by("-created_at")]
        except MongoEngineException:
            return Response(DB_ERROR, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        return Response({"count": len(tasks), "results": tasks}, status=status.HTTP_200_OK)

    # POST - create a task
    serializer = TaskCreateSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"detail": "Please check the fields below.", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    try:
        task = Task(
            owner=request.user,
            title=data["title"],
            description=data.get("description", ""),
            status=data.get("status", "pending"),
        )
        task.save()
    except ValidationError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    except MongoEngineException:
        return Response(DB_ERROR, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    return Response(task.to_dict(), status=status.HTTP_201_CREATED)


@api_view(["GET", "PATCH", "DELETE"])
def task_detail(request, task_id):
    try:
        task = get_owned_task(task_id, request.user)
    except (DoesNotExist, ValidationError):
        # ValidationError here means the id isn't a valid ObjectId at all.
        return Response({"detail": "Task not found."}, status=status.HTTP_404_NOT_FOUND)
    except MongoEngineException:
        return Response(DB_ERROR, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    if request.method == "GET":
        return Response(task.to_dict(), status=status.HTTP_200_OK)

    if request.method == "DELETE":
        try:
            task.delete()
        except MongoEngineException:
            return Response(DB_ERROR, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(status=status.HTTP_204_NO_CONTENT)

    # PATCH - update title / description / status
    serializer = TaskUpdateSerializer(data=request.data, partial=True)
    if not serializer.is_valid():
        return Response(
            {"detail": "Please check the fields below.", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    if not data:
        return Response(
            {"detail": "Nothing to update."}, status=status.HTTP_400_BAD_REQUEST
        )

    for field in ("title", "description", "status"):
        if field in data:
            setattr(task, field, data[field])
    task.updated_at = utcnow()

    try:
        task.save()
    except ValidationError as exc:
        return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    except MongoEngineException:
        return Response(DB_ERROR, status=status.HTTP_503_SERVICE_UNAVAILABLE)

    return Response(task.to_dict(), status=status.HTTP_200_OK)
