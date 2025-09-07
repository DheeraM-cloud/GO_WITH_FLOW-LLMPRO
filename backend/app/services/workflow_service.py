import logging
import time
from typing import Dict, Any, List, Optional, Tuple
from sqlalchemy.orm import Session
from app.models.workflow import Workflow, WorkflowComponent, WorkflowConnection
from app.services.document_service import DocumentService
from app.services.llm_service import LLMService
from app.services.embedding_service import EmbeddingService
from app.schemas.workflow import WorkflowExecutionRequest, WorkflowExecutionResponse

logger = logging.getLogger(__name__)

class WorkflowService:
    def __init__(self):
        # Lazy init heavy services to avoid failing lightweight endpoints
        self.document_service: Optional[DocumentService] = None
        self.llm_service: Optional[LLMService] = None
        self.embedding_service: Optional[EmbeddingService] = None

    def _get_document_service(self) -> DocumentService:
        if self.document_service is None:
            self.document_service = DocumentService()
        return self.document_service

    def _get_llm_service(self) -> LLMService:
        if self.llm_service is None:
            self.llm_service = LLMService()
        return self.llm_service
    
    def execute_workflow(self, request: WorkflowExecutionRequest, db: Session) -> WorkflowExecutionResponse:
        """Execute a workflow based on the request"""
        start_time = time.time()
        
        try:
            # Get workflow and validate
            workflow = db.query(Workflow).filter_by(id=request.workflow_id).first()
            if not workflow:
                raise ValueError(f"Workflow {request.workflow_id} not found")
            
            if not workflow.is_active:
                raise ValueError(f"Workflow {request.workflow_id} is not active")
            
            # Get workflow components and connections
            components = db.query(WorkflowComponent).filter_by(workflow_id=workflow.id).all()
            connections = db.query(WorkflowConnection).filter_by(workflow_id=workflow.id).all()
            
            # Validate workflow structure
            self._validate_workflow_structure(components, connections)
            
            # Build execution graph
            execution_graph = self._build_execution_graph(components, connections)
            
            # Execute workflow
            result = self._execute_workflow_graph(
                execution_graph, 
                request.query, 
                request.additional_context or {},
                db
            )
            
            execution_time = time.time() - start_time
            
            # Build human-readable executed components list (ids as strings)
            executed_components = [str(cid) for cid in execution_graph.keys()]

            return WorkflowExecutionResponse(
                success=True,
                response=result,
                execution_time=execution_time,
                components_executed=executed_components,
                metadata={"workflow_id": workflow.id, "workflow_name": workflow.name}
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(f"Workflow execution failed: {e}")
            
            return WorkflowExecutionResponse(
                success=False,
                response="",
                execution_time=execution_time,
                components_executed=[],
                error_message=str(e)
            )
    
    def _validate_workflow_structure(self, components: List[WorkflowComponent], 
                                   connections: List[WorkflowConnection]):
        """Validate that the workflow has a valid structure"""
        if not components:
            raise ValueError("Workflow must have at least one component")
        
        # Check for required component types
        component_types = [comp.component_type for comp in components]
        if "user_query" not in component_types:
            raise ValueError("Workflow must have a user_query component")
        if "output" not in component_types:
            raise ValueError("Workflow must have an output component")
        
        # Check for cycles in connections
        if self._has_cycles(components, connections):
            raise ValueError("Workflow contains cycles")
    
    def _has_cycles(self, components: List[WorkflowComponent], 
                    connections: List[WorkflowConnection]) -> bool:
        """Check if the workflow has cycles using DFS"""
        # Build adjacency list
        graph = {comp.id: [] for comp in components}
        for conn in connections:
            graph[conn.source_component_id].append(conn.target_component_id)
        
        # DFS to detect cycles
        visited = set()
        rec_stack = set()
        
        def dfs(node):
            visited.add(node)
            rec_stack.add(node)
            
            for neighbor in graph.get(node, []):
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True
            
            rec_stack.remove(node)
            return False
        
        for node in graph:
            if node not in visited:
                if dfs(node):
                    return True
        
        return False
    
    def _build_execution_graph(self, components: List[WorkflowComponent], 
                              connections: List[WorkflowConnection]) -> Dict[int, Dict[str, Any]]:
        """Build an execution graph from components and connections"""
        # Create component lookup
        component_map = {comp.id: comp for comp in components}
        
        # Build adjacency list
        graph = {}
        for comp in components:
            graph[comp.id] = {
                "component": comp,
                "dependencies": [],
                "dependents": [],
                "executed": False,
                "result": None
            }
        
        # Add connections
        for conn in connections:
            source_id = conn.source_component_id
            target_id = conn.target_component_id
            
            if source_id in graph and target_id in graph:
                graph[source_id]["dependents"].append(target_id)
                graph[target_id]["dependencies"].append(source_id)
        
        return graph
    
    def _execute_workflow_graph(self, execution_graph: Dict[int, Dict[str, Any]], 
                               query: str, context: Dict[str, Any], 
                               db: Session) -> str:
        """Execute the workflow graph in topological order"""
        # Find components with no dependencies (entry points)
        ready_components = [
            comp_id for comp_id, comp_data in execution_graph.items()
            if not comp_data["dependencies"]
        ]
        
        execution_order = []
        
        # Topological sort
        while ready_components:
            comp_id = ready_components.pop(0)
            execution_order.append(comp_id)
            
            # Mark as executed
            execution_graph[comp_id]["executed"] = True
            
            # Check dependents
            for dependent_id in execution_graph[comp_id]["dependents"]:
                dependent = execution_graph[dependent_id]
                dependent["dependencies"].remove(comp_id)
                
                if not dependent["dependencies"]:
                    ready_components.append(dependent_id)
        
        # Execute components in order
        for comp_id in execution_order:
            comp_data = execution_graph[comp_id]
            component = comp_data["component"]
            
            # Execute component
            result = self._execute_component(component, query, context, execution_graph, db)
            comp_data["result"] = result
            
            # Update context with result
            context[f"component_{comp_id}_result"] = result
        
        # Find output component and return its result
        output_components = [
            comp_id for comp_id, comp_data in execution_graph.items()
            if comp_data["component"].component_type == "output"
        ]
        
        if output_components:
            return execution_graph[output_components[0]]["result"]
        else:
            return "No output component found in workflow"
    
    def _execute_component(self, component: WorkflowComponent, query: str, 
                          context: Dict[str, Any], execution_graph: Dict[int, Dict[str, Any]], 
                          db: Session) -> str:
        """Execute a single component"""
        try:
            component_type = component.component_type
            config = component.configuration or {}
            
            if component_type == "user_query":
                return self._execute_user_query_component(query, config)
            
            elif component_type == "knowledge_base":
                return self._execute_knowledge_base_component(query, config, context, db)
            
            elif component_type == "llm_engine":
                return self._execute_llm_engine_component(query, config, context, db)
            
            elif component_type == "output":
                return self._execute_output_component(query, config, context, execution_graph)
            
            else:
                raise ValueError(f"Unknown component type: {component_type}")
                
        except Exception as e:
            logger.error(f"Error executing component {component.id}: {e}")
            return f"Error executing component: {str(e)}"
    
    def _execute_user_query_component(self, query: str, config: Dict[str, Any]) -> str:
        """Execute user query component"""
        return query
    
    def _execute_knowledge_base_component(self, query: str, config: Dict[str, Any], 
                                        context: Dict[str, Any], db: Session) -> str:
        """Execute knowledge base component"""
        try:
            # Get document IDs from config or context
            document_ids = config.get("document_ids", [])
            if not document_ids:
                # Search all documents
                search_results = self._get_document_service().search_documents(query, document_ids=None, top_k=5)
            else:
                # Search specific documents
                search_results = self._get_document_service().search_documents(query, document_ids, top_k=5)
            
            if not search_results:
                return "No relevant documents found."
            
            # Format context from search results
            context_parts = []
            for result in search_results:
                context_parts.append(f"Document: {result['document']}")
                if result.get('metadata'):
                    context_parts.append(f"Metadata: {result['metadata']}")
            
            context_text = "\n\n".join(context_parts)
            return context_text
            
        except Exception as e:
            logger.error(f"Error in knowledge base component: {e}")
            return f"Error retrieving knowledge: {str(e)}"
    
    def _execute_llm_engine_component(self, query: str, config: Dict[str, Any], 
                                     context: Dict[str, Any], db: Session) -> str:
        """Execute LLM engine component"""
        try:
            # Get configuration
            system_prompt = config.get("system_prompt", "You are a helpful assistant.")
            use_web_search = config.get("use_web_search", False)
            temperature = config.get("temperature", 0.7)
            max_length = config.get("max_length", 200)
            
            # Build context
            context_text = None
            if context:
                # Look for knowledge base results
                for key, value in context.items():
                    if key.startswith("component_") and key.endswith("_result"):
                        if "knowledge_base" in str(value) or "Document:" in str(value):
                            context_text = str(value)
                            break
            
            # Perform web search if enabled
            web_results = []
            if use_web_search:
                web_results = self._get_llm_service().web_search(query)
                if web_results:
                    web_context = "\n".join([f"{r['title']}: {r['snippet']}" for r in web_results])
                    if context_text:
                        context_text += f"\n\nWeb Search Results:\n{web_context}"
                    else:
                        context_text = f"Web Search Results:\n{web_context}"
            
            # Generate response
            response = self._get_llm_service().generate_response(
                query=query,
                context=context_text,
                system_prompt=system_prompt
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error in LLM engine component: {e}")
            return f"Error generating response: {str(e)}"
    
    def _execute_output_component(self, query: str, config: Dict[str, Any], 
                                 context: Dict[str, Any], execution_graph: Dict[int, Dict[str, Any]]) -> str:
        """Execute output component"""
        try:
            # Look for LLM engine results
            llm_results = []
            for comp_id, comp_data in execution_graph.items():
                if (comp_data["component"].component_type == "llm_engine" and 
                    comp_data["executed"] and comp_data["result"]):
                    llm_results.append(comp_data["result"])
            
            if llm_results:
                return llm_results[-1]  # Return the last LLM result
            else:
                return "No response generated from LLM engine."
                
        except Exception as e:
            logger.error(f"Error in output component: {e}")
            return f"Error in output component: {str(e)}"
    
    def create_workflow(self, name: str, description: str, db: Session) -> Workflow:
        """Create a new workflow"""
        try:
            workflow = Workflow(name=name, description=description)
            db.add(workflow)
            db.commit()
            db.refresh(workflow)
            return workflow
        except Exception as e:
            logger.error(f"Error creating workflow: {e}")
            raise
    
    def get_workflow(self, workflow_id: int, db: Session) -> Optional[Workflow]:
        """Get a workflow by ID"""
        return db.query(Workflow).filter_by(id=workflow_id).first()
    
    def list_workflows(self, db: Session) -> List[Workflow]:
        """List all workflows"""
        return db.query(Workflow).all()
    
    def delete_workflow(self, workflow_id: int, db: Session):
        """Delete a workflow and all its components"""
        try:
            workflow = db.query(Workflow).filter_by(id=workflow_id).first()
            if workflow:
                db.delete(workflow)
                db.commit()
        except Exception as e:
            logger.error(f"Error deleting workflow: {e}")
            raise
