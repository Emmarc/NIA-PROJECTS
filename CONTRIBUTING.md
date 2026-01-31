# Contributing to OTDR to D365 Integration

Thank you for your interest in contributing! This document provides guidelines for contributing to this project.

## 🎯 How to Contribute

### Reporting Bugs

If you find a bug, please open an issue with:
- **Clear title** describing the problem
- **Steps to reproduce** the issue
- **Expected behavior** vs actual behavior
- **Environment details** (OS, Python version, Chrome version)
- **Error messages** or screenshots if applicable

### Suggesting Enhancements

For feature requests or enhancements:
- Open an issue with the `enhancement` label
- Describe the feature and its benefits
- Explain use cases
- Provide examples if possible

### Pull Requests

1. **Fork the repository**
   ```bash
   git clone https://github.com/YOUR-USERNAME/otdr-to-d365.git
   ```

2. **Create a feature branch**
   ```bash
   git checkout -b feature/your-feature-name
   ```

3. **Make your changes**
   - Write clear, commented code
   - Follow existing code style
   - Test thoroughly

4. **Commit your changes**
   ```bash
   git add .
   git commit -m "Add feature: description"
   ```

5. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```

6. **Open a Pull Request**
   - Provide clear description
   - Reference related issues
   - Explain what was changed and why

## 📝 Code Style

### Python Guidelines

- Follow PEP 8 style guide
- Use meaningful variable names
- Add docstrings to functions
- Keep functions focused and small
- Comment complex logic

### Example:

```python
def process_fiber_data(fiber_id, trace_files, base_dir):
    """
    Process OTDR trace files for a single fiber.
    
    Args:
        fiber_id: Unique identifier for the fiber
        trace_files: Dict with '1310' and '1550' filenames
        base_dir: Directory containing the files
    
    Returns:
        dict: Processed fiber data with attenuations and length
    """
    # Implementation
    pass
```

## 🧪 Testing

Before submitting:
- Test with various `.sor` file formats
- Verify color detection works correctly
- Check D365 integration doesn't break
- Test all three filling modes (Manual, Batch, Auto)
- Ensure error handling works properly

## 📚 Documentation

When adding features:
- Update README.md if user-facing
- Update QUICK_START.md if it affects workflow
- Add inline comments for complex code
- Update docstrings

## 🐛 Bug Fix Checklist

- [ ] Issue is clearly identified
- [ ] Root cause is understood
- [ ] Fix is tested and verified
- [ ] No regressions introduced
- [ ] Documentation updated if needed

## ✨ Feature Checklist

- [ ] Feature is well-defined
- [ ] Code is clean and commented
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] Backward compatible (if applicable)

## 🔍 Code Review Process

Pull requests will be reviewed for:
- Code quality and style
- Functionality and correctness
- Test coverage
- Documentation completeness
- Breaking changes (should be avoided)

## 💬 Communication

- Be respectful and constructive
- Provide clear explanations
- Be open to feedback
- Help others when you can

## 🎓 Areas for Contribution

### High Priority
- Additional OTDR format support
- Enhanced error handling
- Performance improvements
- Better logging system

### Medium Priority
- UI improvements
- Configuration file support
- Additional ERP systems
- Multi-language support

### Documentation
- Video tutorials
- More examples
- FAQ section
- Troubleshooting guides

## 🚀 Development Setup

1. Clone the repository
2. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Make your changes
5. Test thoroughly

## 📋 Commit Message Guidelines

Use clear, descriptive commit messages:

```
Add feature: color detection from filenames
Fix bug: handle missing wavelength files
Update docs: add troubleshooting section
Refactor: improve OTDR parsing logic
```

## ❓ Questions?

If you have questions about contributing:
- Open an issue with the `question` label
- Check existing issues and discussions
- Review documentation

Thank you for contributing! 🎉
