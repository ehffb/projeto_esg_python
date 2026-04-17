# ESG Portal frontend-react - Installation & Running Guide

## 📋 Prerequisites

Before starting, ensure you have:
- **Node.js 18+** installed ([download](https://nodejs.org/))
- **npm** (comes with Node.js) or **yarn**
- Your FastAPI backend running on `http://localhost:8000`

This guide is for the official frontend folder: `frontend-react/`.

## 🚀 Quick Start

### 1. Navigate to frontend directory
```bash
cd frontend-react
```

### 2. Install dependencies
```bash
npm install
```

This will install:
- Next.js (React framework on Node.js)
- React & React-DOM
- Tailwind CSS (styling)
- Axios (HTTP client)

### 3. Start development server
```bash
npm run dev
```

You'll see:
```
> esg-portal-frontend@1.0.0 dev
> next dev -p 3000

> Local: http://localhost:3000
```

### 4. Open in browser
Visit: **http://localhost:3000**

You should see the login page matching your design!

---

## 🎨 What You'll See

A professional login screen with:
- **Left panel**: Red (ESG brand) with security features
- **Right panel**: Login form with email/password inputs
- **Responsive**: Works on desktop, tablet, and mobile
- **User-type selector**: Switch between Colaborador and Fornecedor

---

## 📝 Troubleshooting

### Port 3000 already in use?
```bash
npm run dev -- -p 3001
```

### API connection errors?
Check that FastAPI is running at `http://localhost:8000`

Edit `.env.local` if needed:
```env
NEXT_PUBLIC_API_BASE_URL=http://your-fastapi-url:8000
```

### Node modules issues?
```bash
rm -rf node_modules package-lock.json
npm install
```

---

## 🔧 Development

### Edit styles
- Global: `src/styles/globals.css`
- Tailwind config: `tailwind.config.ts`

### Add new pages
Create files in `src/pages/`

### Add new components
Create files in `src/components/`

---

## 🏗️ Build for Production

```bash
npm run build
npm start
```

App runs at `http://localhost:3000` in production mode.

---

## 📦 Next Steps

Once running, you can:
1. Customize colors (in `tailwind.config.ts`)
2. Add more pages in `src/pages/`
3. Create reusable components in `src/components/`
4. Integrate with your FastAPI endpoints
