import MapSection from "./components/MapSection";
import NewsSection from "./components/NewsSection";
import RegulationSection from "./components/RegulationSection";

// Django renders the header and the rest of the page around this.
export default function App() {
  return (
    <>
      <MapSection />
      <RegulationSection />
      <NewsSection />
    </>
  );
}
