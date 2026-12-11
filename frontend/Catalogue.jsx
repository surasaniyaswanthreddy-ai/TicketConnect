import React,{useState,useEffect} from 'react';
import './catalogue.css';

export default function Catalogue(){
 const [movies,setMovies]=useState([]);
 const [search,setSearch]=useState('');
 const [language,setLanguage]=useState('All');
 const [page,setPage]=useState(1);
 const [category,setCategory]=useState('All');
 const [photos,setPhotos]=useState(false);
 const [error,setError]=useState('');
 const [loading,setLoading]=useState(true);

 useEffect(()=>{
  fetch('/movies.json')
   .then(r=>{if(!r.ok)throw Error('Movie catalogue not found');return r.json()})
   .then(setMovies)
   .catch(e=>setError(e.message))
   .finally(()=>setLoading(false));
 },[]);

 const languages=['All',...new Set(movies.map(m=>m.language))];
 const filtered=movies.filter(m=>
  (category==='All'||m.category===category)&&
  (language==='All'||m.language===language)&&
  (!photos||m.poster)&&
  m.title.toLowerCase().includes(search.toLowerCase())
 );
 const total=Math.max(1,Math.ceil(filtered.length/30));
 const current=Math.min(page,total);

 return <section className="tc-catalogue">
  <div className="tc-banner">
   <div className="tc-eyebrow">TICKETCONNECT • CINEMA</div>
   <h1>Big screen.<br/>Bigger experiences.</h1>
   <p>Discover movies across languages and cultures.</p>
   <a href="#tc-movies">Explore movies</a>
  </div>
  <div className="tc-stats">
   <span>{movies.length.toLocaleString()} Movies</span>
   <span>{languages.length-1} Languages</span>
   <span>Discover worldwide cinema</span>
  </div>
  <div id="tc-movies" className="tc-heading">
   <h2>Explore all movies</h2>
   <span>{filtered.length} results</span>
  </div>
  <div className="tc-languages">
{['All','Latest Releases','2026 Hits','Blockbuster Hits'].map(c=>
<button key={c} className={category===c?'active':''}
onClick={()=>{setCategory(c);setPage(1)}}>{c}</button>)}
</div>
<div className="tc-filters">
   <input placeholder="Search for your favourite movie..."
    value={search} onChange={e=>{setSearch(e.target.value);setPage(1)}}/>
   <select value={language}
    onChange={e=>{setLanguage(e.target.value);setPage(1)}}>
    {languages.map(l=><option key={l}>{l}</option>)}
   </select>
   <label><input type="checkbox" checked={photos}
    onChange={e=>{setPhotos(e.target.checked);setPage(1)}}/> With photos only</label>
  </div>
  <div className="tc-languages">
   {languages.map(l=><button key={l}
    className={language===l?'active':''}
    onClick={()=>{setLanguage(l);setPage(1)}}>{l}</button>)}
  </div>
  {loading&&<p>Loading movies...</p>}
  {error&&<p>{error}. Run the movie importer first.</p>}
  {!loading&&!error&&!filtered.length&&<p>No matching movies.</p>}
  <div className="tc-grid">
   {filtered.slice((current-1)*30,current*30).map(m=>
    <div className="tc-card" key={m.pageid}>
     <div className="tc-poster">
      <div className="tc-placeholder">
       <span>🎬</span><strong>{m.title}</strong>
      </div>
      {m.poster&&<img src={m.poster} alt={m.title}
       loading="lazy"
       onError={e=>{e.currentTarget.style.display='none'}}/>}
      <span className="tc-tag">{m.language}</span>
     </div>
     <div className="tc-info">
      <h3>{m.title}</h3>
      <p>{m.language} Cinema</p>
      {m.source&&<a href={m.source} target="_blank"
       rel="noreferrer">Movie details</a>}
     </div>
    </div>
   )}
  </div>
  <div className="tc-pagination">
   <button disabled={current===1}
    onClick={()=>{setPage(current-1);document.getElementById('tc-movies').scrollIntoView()}}>Previous</button>
   <span>Page {current} of {total}</span>
   <button disabled={current===total}
    onClick={()=>{setPage(current+1);document.getElementById('tc-movies').scrollIntoView()}}>Next</button>
  </div>
  <footer>TicketConnect • Movie information from Wikipedia.
   Demo booking sessions are listed separately.</footer>
 </section>
}

