import { Card } from '../../components/ui';

export const ProductsPage = () => {
  return (
    <div className="grid grid-cols-4 gap-8">
      <aside className="col-span-1 space-y-6">
        <Card>
          <h2 className="text-xl font-heading mb-4">Filters</h2>
          {/* Filter components will go here */}
        </Card>
      </aside>
      
      <main className="col-span-3">
        <div className="mb-6 flex justify-between items-center">
          <h1 className="text-3xl font-heading">All Watches</h1>
          <select className="px-4 py-2 border rounded">
            <option>Sort by: Featured</option>
            <option>Price: Low to High</option>
            <option>Price: High to Low</option>
            <option>Newest First</option>
          </select>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3, 4, 5, 6].map((item) => (
            <Card key={item}>
              <div className="h-48 bg-gray-200 rounded-md mb-4" />
              <h3 className="font-heading text-xl mb-2">Luxury Watch {item}</h3>
              <p className="text-gray-600 mb-4">
                Elegant timepiece with exceptional craftsmanship
              </p>
              <p className="font-numbers text-xl">$9,999</p>
            </Card>
          ))}
        </div>
      </main>
    </div>
  );
};