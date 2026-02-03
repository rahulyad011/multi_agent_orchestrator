# 📓 Multi-Agent Orchestrator Notebooks

This directory contains interactive Jupyter notebooks for exploring, understanding, and testing the Multi-Agent Orchestrator System.

## 📚 Available Notebooks

### 1. `multi_agent_orchestrator_playground.ipynb`

**A comprehensive, interactive playground** covering all backend components of the system.

**Topics Covered:**
- 🏗️ System Architecture Overview
- 🔧 MCP Server & Document Retrieval
- 🤖 Sub-Agents (RAG, SQL, Web Search, Image Processing)
- 🎯 Master Agents (Text & Image)
- 🎭 Orchestrator Agent
- 🔗 A2A Protocol Communication
- 🧪 End-to-End Testing
- 🛠️ Custom Agent Development

**Perfect for:**
- Understanding the system architecture
- Testing individual components
- Learning A2A protocol
- Developing custom agents
- Debugging and experimentation

## 🚀 Getting Started

### Prerequisites

1. **Install Jupyter**:
   ```bash
   # Using uv (recommended)
   uv pip install jupyter notebook ipython
   
   # Or using pip
   pip install jupyter notebook ipython
   ```

2. **Ensure agents are running**:
   ```bash
   cd ..
   ./start_all.sh
   ```

3. **Set up environment variables**:
   Make sure your `.env` file is configured with `GOOGLE_API_KEY` and other required variables.

### Running the Notebooks

#### Option 1: Jupyter Notebook (Classic)

```bash
# From the notebooks directory
jupyter notebook

# Or from project root
jupyter notebook notebooks/
```

This will open Jupyter in your browser. Click on the notebook you want to explore.

#### Option 2: JupyterLab (Modern Interface)

```bash
# Install JupyterLab if not already installed
uv pip install jupyterlab

# Launch JupyterLab
jupyter lab

# Or from project root
jupyter lab notebooks/
```

#### Option 3: VS Code

If you're using VS Code with the Jupyter extension:
1. Open the notebook file
2. Select the Python kernel (the one with your virtual environment)
3. Run cells interactively

## 📖 Notebook Structure

Each notebook follows this structure:

1. **Setup Section**: Environment configuration and imports
2. **Concept Explanation**: Clear markdown explanations
3. **Interactive Examples**: Runnable code cells
4. **Testing Section**: Hands-on experiments
5. **Summary**: Key takeaways and next steps

## 🎯 Learning Path

**For Beginners:**
1. Start with Section 1 (Architecture Overview)
2. Follow through Section 2 (Setup)
3. Explore Section 3-6 to understand components
4. Try Section 8 for end-to-end testing

**For Advanced Users:**
1. Jump to Section 7 (A2A Protocol)
2. Explore Section 9 (Custom Agent Development)
3. Use the notebook as a testing playground

**For Developers:**
1. Use helper functions for debugging
2. Test individual agents directly
3. Experiment with custom agent creation
4. Monitor system behavior

## 💡 Tips and Best Practices

### Working with Notebooks

1. **Run cells in order**: Some cells depend on previous ones
2. **Restart kernel if stuck**: `Kernel → Restart & Clear Output`
3. **Check agent status first**: Run the health check before testing
4. **Save frequently**: Notebooks auto-save, but manual saves are good practice

### Testing and Debugging

1. **Start simple**: Test individual components before full system
2. **Check logs**: Look in `../logs/` directory for agent logs
3. **Use print statements**: Add debugging output as needed
4. **Modify queries**: Experiment with different inputs

### Environment Issues

If you encounter import errors:
```python
# Add project root to path
import sys
import os
project_root = os.path.abspath('..')
sys.path.insert(0, project_root)
```

If API key issues:
```python
# Load environment variables
from dotenv import load_dotenv
load_dotenv('../.env')
```

## 🔧 Customization

### Adding Custom Cells

Feel free to add your own cells to:
- Test specific scenarios
- Debug particular components
- Experiment with new features
- Document your findings

### Creating New Notebooks

Template structure for new notebooks:

```python
# 1. Setup and imports
import os
import sys
# ... other imports

# 2. Configuration
# Load env, set paths, etc.

# 3. Content sections with markdown
# Each section should have:
# - Clear explanation (markdown)
# - Runnable examples (code)
# - Expected output

# 4. Summary and cleanup
```

## 📊 Example Use Cases

### Use Case 1: Understanding Agent Routing

Run the orchestrator test cells to see how queries are routed:
- Text queries → Text Master → Appropriate sub-agent
- Image queries → Image Master → Appropriate sub-agent

### Use Case 2: Testing MCP Tools

Test document retrieval:
1. Add documents to MCP server
2. Run search queries
3. Verify results

### Use Case 3: Developing Custom Agents

Follow the custom agent template:
1. Define agent class
2. Implement tools
3. Test locally
4. Integrate with master agent

### Use Case 4: Debugging Issues

Use health checks and direct agent calls:
1. Check which agents are running
2. Test problematic agent directly
3. Examine response structure
4. Fix issues

## 🐛 Troubleshooting

### Common Issues

**Problem**: Cells hang or don't complete
- **Solution**: Ensure agents are running (`./start_all.sh`)

**Problem**: Import errors
- **Solution**: Check that project root is in Python path

**Problem**: API errors
- **Solution**: Verify `GOOGLE_API_KEY` is set in `.env`

**Problem**: Connection timeout
- **Solution**: Increase timeout in httpx.AsyncClient

**Problem**: Async errors
- **Solution**: Use `await` keyword for async functions

### Getting Help

1. Check agent logs in `../logs/`
2. Run `../check_status.sh` to verify agents
3. Review error messages carefully
4. Check the main [README](../README.md)

## 📚 Additional Resources

- **Project Documentation**: [../README.md](../README.md)
- **Quick Start Guide**: [../QUICKSTART.md](../QUICKSTART.md)
- **MCP Server Docs**: [../mcp_server/README.md](../mcp_server/README.md)
- **A2A Protocol**: [Google Agentic API](https://github.com/google/agentic-api)
- **Google ADK**: [Agent Development Kit](https://github.com/google/genai-adk)

## 🤝 Contributing

Have ideas for new notebooks or improvements?

1. Create a new notebook in this directory
2. Follow the existing structure and style
3. Add clear explanations and examples
4. Test thoroughly
5. Update this README

## 📝 Notes

- **Performance**: Notebooks use async/await - ensure proper usage
- **State**: Jupyter maintains state between cells - restart if needed
- **Resources**: Some operations may be resource-intensive
- **Updates**: Keep notebooks in sync with codebase changes

## 🎓 Learning Outcomes

After working through the notebooks, you should be able to:

✅ Understand the multi-agent architecture
✅ Explain how A2A protocol works
✅ Test individual agent components
✅ Create custom agents
✅ Debug system issues
✅ Extend the system with new capabilities

---

**Happy Exploring! 🚀**

For questions or issues, refer to the main project documentation or check the agent logs.
