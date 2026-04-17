# ESG Portal - frontend-react (Node.js)

Frontend oficial em Node.js (Next.js + React) com integracao completa ao backend FastAPI.

## Setup

### Prerequisites
- Node.js 18+ 
- npm or yarn

### Installation

```bash
# Navigate to frontend directory
cd frontend-react

# Install dependencies
npm install

# Copy environment example
cp .env.local.example .env.local

# Start development server
npm run dev
```

The app will be available at: **http://localhost:3000**

### Build for Production

```bash
npm run build
npm start
```

## Project Structure

```
frontend-react/
├── src/
│   ├── pages/           # Next.js pages (routes)
│   │   ├── _app.tsx     # App wrapper
│   │   ├── login.tsx    # Login page
│   │   ├── dashboard.tsx # Dashboard page
│   │   └── index.tsx    # Home (redirects to login)
│   ├── components/      # Reusable React components
│   │   ├── LoginLayout.tsx   # Login layout wrapper
│   │   └── LoginForm.tsx     # Login form component
│   ├── lib/             # Utilities & helpers
│   └── styles/          # Global CSS
├── package.json
├── tailwind.config.ts
├── next.config.js
└── tsconfig.json
```

## Features

✅ Professional login design matching the provided mockup
✅ Full-width responsive layout for all screen sizes
✅ TypeScript for type safety
✅ Tailwind CSS for styling
✅ API integration with FastAPI backend
✅ Error handling & loading states
✅ Session management with localStorage
✅ CORS-ready axios configuration

## API Integration

The frontend connects to your FastAPI backend at: `http://localhost:8000`

Key endpoints used:
- `POST /autenticar` - User authentication

## Environment Variables

Edit `.env.local`:

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

## Development Notes

- All form inputs are fully responsive
- Colors follow the ESG brand: Red (#E81F3E)
- Uses Tailwind CSS utility-first approach
- TypeScript ensures type safety across components
- Ready for expansion with additional pages/components
