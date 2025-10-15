import { useState, useEffect } from 'react';
import { Card } from '../../components/ui';

interface Product {
  id: number;
  name: string;
  image: string;
  description: string;
  price: string;
}

export const HomePage = () => {
  const [isLoading, setIsLoading] = useState(true);
  const [products, setProducts] = useState<Product[]>([]);

  useEffect(() => {
    // Simulate API call
    setTimeout(() => {
      setProducts([
        {
          id: 1,
          name: "Royal Oak Chronograph",
          image: "https://images.unsplash.com/photo-1524592094714-0f0654e20314?w=800&auto=format",
          description: "A masterpiece of precision and elegance",
          price: "32,900"
        },
        {
          id: 2,
          name: "Nautilus Blue Dial",
          image: "https://images.unsplash.com/photo-1547996160-81dfa63595aa?w=800&auto=format",
          description: "Iconic design meets modern luxury",
          price: "45,500"
        },
        {
          id: 3,
          name: "Submariner Date",
          image: "https://images.unsplash.com/photo-1587836374828-4dbafa94cf0e?w=800&auto=format",
          description: "The essence of diving excellence",
          price: "28,950"
        },
        {
          id: 4,
          name: "Portuguese Chronograph",
          image: "https://images.unsplash.com/photo-1639037687537-21b42c09f52a?w=800&auto=format",
          description: "Timeless elegance in every detail",
          price: "22,400"
        }
      ]);
      setIsLoading(false);
    }, 1500);
  }, []);

  return (
    <div className="space-y-12">
      {/* Hero Section */}
      <section 
        className="relative min-h-[80vh] flex items-center justify-center overflow-hidden rounded-lg"
        style={{
          backgroundImage: "url('https://images.unsplash.com/photo-1523170335258-f5ed11844a49?q=80&w=3180&auto=format')",
          backgroundSize: 'cover',
          backgroundPosition: 'center'
        }}
      >
        {/* Gradient Overlay */}
        <div className="absolute inset-0 bg-gradient-to-r from-indigo-900/90 to-purple-900/90 mix-blend-multiply" />
        
        {/* Content */}
        <div className="relative z-10 text-center px-4 max-w-5xl mx-auto animate-fade-in">
          <h1 className="text-6xl md:text-7xl font-heading mb-6 text-white font-bold">
            Discover Timeless <span className="gradient-text">Elegance</span>
          </h1>
          <p className="text-xl md:text-2xl text-gray-200 max-w-2xl mx-auto mb-8">
            Explore our curated collection of luxury timepieces from the world's most prestigious brands
          </p>
          <button className="glass px-8 py-4 text-white text-lg font-medium rounded-full hover:shadow-glow transition-all">
            Explore Collection
          </button>
        </div>

        {/* Decorative Elements */}
        <div className="absolute bottom-0 left-0 w-full h-24 bg-gradient-to-t from-black/30 to-transparent" />
      </section>

      {/* Featured Collections */}
      <section>
        <h2 className="text-3xl font-heading mb-8">Featured Collections</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {isLoading ? (
            // Loading Skeletons
            Array(4).fill(0).map((_, index) => (
              <Card key={`skeleton-${index}`} className="group">
                <div className="relative overflow-hidden rounded-lg mb-6">
                  <div className="w-full h-64 animate-skeleton rounded-lg" />
                </div>
                <div className="space-y-4">
                  <div className="h-6 w-3/4 animate-skeleton rounded-md" />
                  <div className="h-4 w-full animate-skeleton rounded-md" />
                  <div className="flex justify-between items-center">
                    <div className="h-6 w-24 animate-skeleton rounded-md" />
                    <div className="h-10 w-32 animate-skeleton rounded-full" />
                  </div>
                </div>
              </Card>
            ))
          ) : (
            // Actual Products
            products.map((watch) => (
              <Card key={watch.id} className="group">
                <div className="relative overflow-hidden rounded-lg mb-6">
                  <img
                    src={watch.image}
                    alt={watch.name}
                    className="w-full h-64 object-cover transform group-hover:scale-110 transition-transform duration-700"
                  />
                  <div className="absolute inset-0 bg-gradient-to-t from-black/60 via-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300" />
                </div>
                <h3 className="font-heading text-xl font-semibold mb-2 gradient-text">{watch.name}</h3>
                <p className="text-gray-600 mb-4">
                  {watch.description}
                </p>
                <div className="flex justify-between items-center">
                  <p className="font-numbers text-xl font-medium">${watch.price}</p>
                  <button className="px-4 py-2 rounded-full text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 transition-colors">
                    View Details
                  </button>
                </div>
              </Card>
            ))
          )}
        </div>
      </section>

      {/* New Arrivals */}
      <section>
        <h2 className="text-3xl font-heading mb-8">New Arrivals</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[1, 2, 3].map((item) => (
            <Card key={item}>
              <div className="h-48 bg-gray-200 rounded-md mb-4" />
              <h3 className="font-heading text-xl mb-2">New Model {item}</h3>
              <p className="text-gray-600">
                Latest addition to our exclusive collection
              </p>
            </Card>
          ))}
        </div>
      </section>

      {/* Newsletter */}
      <section className="bg-primary text-white p-12 rounded-lg text-center">
        <h2 className="text-3xl font-heading mb-4">Stay Updated</h2>
        <p className="mb-6 max-w-2xl mx-auto">
          Subscribe to our newsletter for exclusive offers, new arrivals, and expert insights
        </p>
        <div className="max-w-md mx-auto flex gap-4">
          <input
            type="email"
            placeholder="Enter your email"
            className="flex-1 px-4 py-2 rounded text-text"
          />
          <button className="bg-secondary text-primary px-6 py-2 rounded hover:bg-accent transition-colors">
            Subscribe
          </button>
        </div>
      </section>
    </div>
  );
};