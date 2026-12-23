import { render, screen } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { StatusBadge } from '../components/StatusBadge';
import { StatCard } from '../components/StatCard';
import { LandingPage } from '../pages/LandingPage';
import { AuthProvider } from '../context/AuthContext';
import { GitBranch } from 'lucide-react';

describe('AutoDeploy UI Components', () => {
  it('renders StatusBadge for success and blocked states', () => {
    const { rerender } = render(<StatusBadge status="success" />);
    expect(screen.getByText('Success')).toBeInTheDocument();

    rerender(<StatusBadge status="blocked" />);
    expect(screen.getByText('Blocked')).toBeInTheDocument();
  });

  it('renders StatCard with label and value', () => {
    render(<StatCard label="Connected Repositories" value={4} icon={GitBranch} />);
    expect(screen.getByText('Connected Repositories')).toBeInTheDocument();
    expect(screen.getByText('4')).toBeInTheDocument();
  });

  it('renders LandingPage headline', () => {
    render(
      <AuthProvider>
        <BrowserRouter>
          <LandingPage />
        </BrowserRouter>
      </AuthProvider>
    );
    expect(screen.getByText(/Ship Code\./i)).toBeInTheDocument();
    expect(screen.getByText(/Automatically\./i)).toBeInTheDocument();
  });
});
