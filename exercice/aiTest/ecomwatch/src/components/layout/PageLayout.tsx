import type { PropsWithChildren } from 'react';
import { Link, useLocation } from 'react-router-dom';

export const PageLayout = ({ children }: PropsWithChildren) => {
  const location = useLocation();

  const isActive = (path: string) => {
    return location.pathname === path;
  };

  const navLinkClass = (path: string) => 
    `px-4 py-2 ${isActive(path) ? 'text-secondary' : 'text-white hover:text-secondary'} transition-colors`;

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <header className="bg-primary text-white">
        <div className="container mx-auto px-4">
          <nav className="flex items-center justify-between h-16">
            <Link to="/" className="text-2xl font-heading hover:text-secondary transition-colors">
              Luxury Timepiece Haven
            </Link>
            <div className="space-x-4">
              <Link to="/" className={navLinkClass('/')}>Home</Link>
              <Link to="/products" className={navLinkClass('/products')}>Products</Link>
              <Link to="/login" className={navLinkClass('/login')}>Sign In</Link>
            </div>
          </nav>
        </div>
      </header>

      <main className="container mx-auto px-4 py-8 flex-grow">
        {children}
      </main>

      <footer className="bg-primary text-white py-8">
        <div className="container mx-auto px-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div>
              <h3 className="font-heading text-xl mb-4">About Us</h3>
              <p className="text-gray-300">
                Luxury Timepiece Haven is your destination for exclusive watches
                and exceptional craftsmanship.
              </p>
            </div>
            <div>
              <h3 className="font-heading text-xl mb-4">Quick Links</h3>
              <ul className="space-y-2">
                <li>
                  <Link to="/products" className="text-gray-300 hover:text-secondary">
                    New Arrivals
                  </Link>
                </li>
                <li>
                  <Link to="/products" className="text-gray-300 hover:text-secondary">
                    Featured Collections
                  </Link>
                </li>
                <li>
                  <Link to="/products" className="text-gray-300 hover:text-secondary">
                    Special Offers
                  </Link>
                </li>
              </ul>
            </div>
            <div>
              <h3 className="font-heading text-xl mb-4">Contact</h3>
              <ul className="space-y-2 text-gray-300">
                <li>Email: info@luxurytimepiece.com</li>
                <li>Phone: +1 (555) 123-4567</li>
                <li>Address: 123 Luxury Lane, Beverly Hills, CA 90210</li>
              </ul>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
};