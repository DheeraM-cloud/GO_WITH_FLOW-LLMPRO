from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.services.workflow_service import WorkflowService
from app.schemas.workflow import (
    WorkflowCreate, WorkflowUpdate, WorkflowResponse,
    WorkflowComponentCreate, WorkflowComponentUpdate, WorkflowComponentResponse,
    WorkflowConnectionCreate, WorkflowConnectionResponse,
    WorkflowExecutionRequest, WorkflowExecutionResponse
)
from app.models.workflow import Workflow, WorkflowComponent, WorkflowConnection

router = APIRouter()
workflow_service = WorkflowService()

# Workflow CRUD operations
@router.post("/", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    workflow_data: WorkflowCreate,
    db: Session = Depends(get_db)
):
    """Create a new workflow"""
    try:
        workflow = workflow_service.create_workflow(
            name=workflow_data.name,
            description=workflow_data.description,
            db=db
        )
        return workflow
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create workflow: {str(e)}"
        )

@router.get("/", response_model=List[WorkflowResponse])
async def list_workflows(db: Session = Depends(get_db)):
    """List all workflows"""
    try:
        return workflow_service.list_workflows(db)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list workflows: {str(e)}"
        )

@router.get("/{workflow_id}", response_model=WorkflowResponse)
async def get_workflow(workflow_id: int, db: Session = Depends(get_db)):
    """Get a workflow by ID"""
    try:
        workflow = workflow_service.get_workflow(workflow_id, db)
        if not workflow:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow {workflow_id} not found"
            )
        return workflow
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get workflow: {str(e)}"
        )

@router.put("/{workflow_id}", response_model=WorkflowResponse)
async def update_workflow(
    workflow_id: int,
    workflow_data: WorkflowUpdate,
    db: Session = Depends(get_db)
):
    """Update a workflow"""
    try:
        workflow = workflow_service.get_workflow(workflow_id, db)
        if not workflow:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow {workflow_id} not found"
            )
        
        # Update fields
        if workflow_data.name is not None:
            workflow.name = workflow_data.name
        if workflow_data.description is not None:
            workflow.description = workflow_data.description
        if workflow_data.is_active is not None:
            workflow.is_active = workflow_data.is_active
        
        db.commit()
        db.refresh(workflow)
        return workflow
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update workflow: {str(e)}"
        )

@router.delete("/{workflow_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workflow(workflow_id: int, db: Session = Depends(get_db)):
    """Delete a workflow"""
    try:
        workflow = workflow_service.get_workflow(workflow_id, db)
        if not workflow:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow {workflow_id} not found"
            )
        
        workflow_service.delete_workflow(workflow_id, db)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete workflow: {str(e)}"
        )

# Workflow Components
@router.post("/{workflow_id}/components", response_model=WorkflowComponentResponse, status_code=status.HTTP_201_CREATED)
async def add_workflow_component(
    workflow_id: int,
    component_data: WorkflowComponentCreate,
    db: Session = Depends(get_db)
):
    """Add a component to a workflow"""
    try:
        # Verify workflow exists
        workflow = workflow_service.get_workflow(workflow_id, db)
        if not workflow:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow {workflow_id} not found"
            )
        
        # Create component
        component = WorkflowComponent(
            workflow_id=workflow_id,
            component_type=component_data.component_type,
            position_x=component_data.position_x,
            position_y=component_data.position_y,
            configuration=component_data.configuration
        )
        
        db.add(component)
        db.commit()
        db.refresh(component)
        return component
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add component: {str(e)}"
        )

@router.get("/{workflow_id}/components", response_model=List[WorkflowComponentResponse])
async def get_workflow_components(workflow_id: int, db: Session = Depends(get_db)):
    """Get all components for a workflow"""
    try:
        components = db.query(WorkflowComponent).filter_by(workflow_id=workflow_id).all()
        return components
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get components: {str(e)}"
        )

@router.put("/{workflow_id}/components/{component_id}", response_model=WorkflowComponentResponse)
async def update_workflow_component(
    workflow_id: int,
    component_id: int,
    component_data: WorkflowComponentUpdate,
    db: Session = Depends(get_db)
):
    """Update a workflow component"""
    try:
        component = db.query(WorkflowComponent).filter_by(
            id=component_id, workflow_id=workflow_id
        ).first()
        
        if not component:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Component {component_id} not found in workflow {workflow_id}"
            )
        
        # Update fields
        if component_data.position_x is not None:
            component.position_x = component_data.position_x
        if component_data.position_y is not None:
            component.position_y = component_data.position_y
        if component_data.configuration is not None:
            component.configuration = component_data.configuration
        
        db.commit()
        db.refresh(component)
        return component
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update component: {str(e)}"
        )

@router.delete("/{workflow_id}/components/{component_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workflow_component(
    workflow_id: int,
    component_id: int,
    db: Session = Depends(get_db)
):
    """Delete a workflow component"""
    try:
        component = db.query(WorkflowComponent).filter_by(
            id=component_id, workflow_id=workflow_id
        ).first()
        
        if not component:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Component {component_id} not found in workflow {workflow_id}"
            )
        
        db.delete(component)
        db.commit()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete component: {str(e)}"
        )

# Workflow Connections
@router.post("/{workflow_id}/connections", response_model=WorkflowConnectionResponse, status_code=status.HTTP_201_CREATED)
async def add_workflow_connection(
    workflow_id: int,
    connection_data: WorkflowConnectionCreate,
    db: Session = Depends(get_db)
):
    """Add a connection between workflow components"""
    try:
        # Verify workflow exists
        workflow = workflow_service.get_workflow(workflow_id, db)
        if not workflow:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Workflow {workflow_id} not found"
            )
        
        # Verify components exist
        source_component = db.query(WorkflowComponent).filter_by(
            id=connection_data.source_component_id, workflow_id=workflow_id
        ).first()
        target_component = db.query(WorkflowComponent).filter_by(
            id=connection_data.target_component_id, workflow_id=workflow_id
        ).first()
        
        if not source_component or not target_component:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Source and target components must exist in the workflow"
            )
        
        # Create connection
        connection = WorkflowConnection(
            workflow_id=workflow_id,
            source_component_id=connection_data.source_component_id,
            target_component_id=connection_data.target_component_id,
            connection_type=connection_data.connection_type
        )
        
        db.add(connection)
        db.commit()
        db.refresh(connection)
        return connection
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add connection: {str(e)}"
        )

@router.get("/{workflow_id}/connections", response_model=List[WorkflowConnectionResponse])
async def get_workflow_connections(workflow_id: int, db: Session = Depends(get_db)):
    """Get all connections for a workflow"""
    try:
        connections = db.query(WorkflowConnection).filter_by(workflow_id=workflow_id).all()
        return connections
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get connections: {str(e)}"
        )

@router.delete("/{workflow_id}/connections/{connection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workflow_connection(
    workflow_id: int,
    connection_id: int,
    db: Session = Depends(get_db)
):
    """Delete a workflow connection"""
    try:
        connection = db.query(WorkflowConnection).filter_by(
            id=connection_id, workflow_id=workflow_id
        ).first()
        
        if not connection:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Connection {connection_id} not found in workflow {workflow_id}"
            )
        
        db.delete(connection)
        db.commit()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete connection: {str(e)}"
        )

# Workflow Execution
@router.post("/{workflow_id}/execute", response_model=WorkflowExecutionResponse)
async def execute_workflow(
    workflow_id: int,
    execution_request: WorkflowExecutionRequest,
    db: Session = Depends(get_db)
):
    """Execute a workflow with a query"""
    try:
        # Ensure workflow_id in request matches path
        if execution_request.workflow_id != workflow_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Workflow ID in request body must match path parameter"
            )
        
        # Execute workflow
        result = workflow_service.execute_workflow(execution_request, db)
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to execute workflow: {str(e)}"
        )
