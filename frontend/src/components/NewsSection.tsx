import { useState } from "react";
import { COUNTRIES, COUNTRY_CODES, formatDate, useApi, type Article, type Country } from "../api";

export default function NewsSection() {
  const { data, failed } = useApi<{ articles: Article[] }>("news");
  const [country, setCountry] = useState<Country | "all">("all");
  const articles = (data?.articles ?? []).filter((a) => country === "all" || a.outletCountry === country);

  return (
    <section id="news" aria-labelledby="news-title">
      <h2 id="news-title">Protests in the news</h2>
      <div className="buttons" role="group" aria-label="Filter by where the news outlet is based">
        <button aria-pressed={country === "all"} onClick={() => setCountry("all")}>All outlets</button>
        {COUNTRY_CODES.map((code) => (
          <button key={code} aria-pressed={country === code} onClick={() => setCountry(code)}>
            {COUNTRIES[code]}
          </button>
        ))}
      </div>
      {failed && <p>The news could not load. Check that the Django server is running, then reload.</p>}
      {data && articles.length === 0 && (
        <p>{data.articles.length === 0 ? "No headlines have been downloaded yet." : "No recent headlines from outlets here."}</p>
      )}
      <ul className="NewsSection-list">
        {articles.map((article) => (
          <li key={article.url} className="NewsSection-item">
            <a href={article.url} target="_blank" rel="noreferrer">{article.title}</a>
            <span className="note NewsSection-outlet">{article.outlet}, {formatDate(article.seenAt)}</span>
          </li>
        ))}
      </ul>
      <p className="note">
        Found automatically by the <a href="https://www.gdeltproject.org/">GDELT Project</a>. The filter
        shows where the outlet is based, which may not be where the protest happened.
      </p>
    </section>
  );
}
