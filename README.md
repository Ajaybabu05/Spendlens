<<<<<<< HEAD
# Spendlens
=======
# SpendLens 💰

A modern, feature-rich expense tracking web application with budget forecasting and beautiful data visualizations.

## Features

- 📊 **Expense Tracking**: Log and categorize all your expenses
- 💹 **Budget Management**: Set monthly budgets and track spending limits
- 📈 **Analytics & Insights**: Visualize spending patterns with interactive charts
- 🔮 **Budget Forecasting**: AI-powered predictions for future spending
- 👥 **Multi-User Support**: Secure authentication system
- 📱 **Responsive Design**: Works beautifully on all devices
- 🎨 **Modern UI**: Clean, intuitive interface with smooth animations

## Technology Stack

### Frontend
- HTML5
- CSS3 (Custom styling with animations)
- JavaScript (Vanilla)
- Jinja2 (Template engine)
- Chart.js (Data visualization)

### Backend
- Python Flask
- SQLite Database
- Werkzeug (Security)

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Local Setup

1. **Clone or download the project**
```bash
cd spendlens
```

2. **Create a virtual environment** (recommended)
```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Run the application**
```bash
python app.py
```

5. **Access the application**
Open your browser and navigate to: `http://localhost:5000`

## Database

The application uses SQLite, which creates a local file `spendlens.db`. The database includes:

- **users**: User authentication and profiles
- **expenses**: All expense transactions
- **budgets**: Monthly budget allocations
- **categories**: Expense categories with custom colors

## Deployment

### Deploy to Render (Free Hosting)

1. **Create a `render.yaml` file** (already included in project)

2. **Push to GitHub**
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin <your-github-repo-url>
git push -u origin main
```

3. **Deploy on Render**
   - Go to [Render.com](https://render.com)
   - Sign up/Login
   - Click "New +" → "Web Service"
   - Connect your GitHub repository
   - Render will auto-detect Flask and deploy

### Deploy to PythonAnywhere

1. **Create account** at [PythonAnywhere.com](https://www.pythonanywhere.com)

2. **Upload project files** via Files tab

3. **Create virtual environment** in Bash console:
```bash
mkvirtualenv spendlens --python=python3.10
pip install -r requirements.txt
```

4. **Configure Web App**
   - Go to Web tab
   - Add new web app
   - Choose Manual configuration
   - Python 3.10
   - Set source code directory
   - Set working directory
   - Edit WSGI file to point to your app

### Deploy to Heroku

1. **Install Heroku CLI**

2. **Create `Procfile`**:
```
web: gunicorn app:app
```

3. **Deploy**:
```bash
heroku login
heroku create your-app-name
git push heroku main
```

### Environment Variables for Production

For production deployment, set these environment variables:

- `SECRET_KEY`: A secure random string
- `DATABASE_URL`: Path to your database (optional, defaults to local SQLite)

## Usage Guide

### First Time Setup

1. **Register**: Create a new account with username, email, and password
2. **Login**: Access your dashboard
3. **Add Categories**: Default categories are created automatically
4. **Add Expenses**: Click "+ Add Expense" to log transactions
5. **Set Budgets**: Navigate to Budget page and set monthly limits
6. **View Analytics**: Check the Analytics page for insights

### Default Categories

- 🍔 Food & Dining
- 🚗 Transportation
- 🛍️ Shopping
- 🎬 Entertainment
- 💡 Bills & Utilities
- 🏥 Healthcare
- 📚 Education
- 📦 Others

## Features in Detail

### Dashboard
- Quick expense overview
- Monthly spending summary
- Category breakdown
- Recent transactions

### Analytics
- Monthly spending trends (line chart)
- Category distribution (doughnut chart)
- Daily spending patterns (bar chart)
- Budget forecasting with AI

### Budget Management
- Set monthly budgets per category
- Visual progress bars
- Budget vs. actual spending
- Alert when approaching limits

### Expense Management
- Full transaction history
- Quick add/delete functionality
- Date-based filtering
- Category-wise organization

## Security Features

- Password hashing with Werkzeug
- Session-based authentication
- CSRF protection
- SQL injection prevention
- Input validation

## Browser Support

- Chrome (recommended)
- Firefox
- Safari
- Edge
- Mobile browsers

## Customization

### Changing Colors
Edit `/static/css/style.css` and modify the CSS variables:
```css
:root {
    --primary: #FF6B6B;
    --secondary: #4ECDC4;
    --success: #06D6A0;
    /* ... */
}
```

### Adding Categories
Categories are created automatically on registration. To add more:
1. Insert into the `categories` table
2. Or modify the registration flow in `app.py`

### Custom Forecasting
The forecast algorithm in `/api/forecast` uses simple linear regression. You can replace it with more sophisticated models.

## Troubleshooting

**Database errors**: Delete `spendlens.db` and restart the app to recreate

**Port already in use**: Change the port in `app.py`:
```python
app.run(debug=True, host='0.0.0.0', port=5001)
```

**Dependencies issues**: Ensure you're using Python 3.8+ and have activated the virtual environment

## Future Enhancements

- [ ] Export data to CSV/PDF
- [ ] Recurring expenses
- [ ] Multi-currency support
- [ ] Receipt image uploads
- [ ] Email notifications
- [ ] Mobile app version
- [ ] Advanced ML forecasting
- [ ] Collaborative budgets

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues.

## License

This project is open source and available under the MIT License.

## Support

For issues, questions, or suggestions, please create an issue in the repository.

## Credits

Developed with ❤️ using Flask, Chart.js, and modern web technologies.

---

**Happy Tracking! 💰📊**
>>>>>>> 77e3966 (Initial commit - SpendLens project)
