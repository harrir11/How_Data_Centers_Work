# How Data Centers Work

An interactive explainer on what powers data centers in the US, UK and Australia, and how to make them greener.

**Status:** in progress

## The idea

Scroll through the parts of a data center, see how they fit together, and learn what they mean for pollution, water and the climate. The interactive parts will be optional, so you can skip them and keep reading.

The first piece is a map of how energy flows to data centers in the three countries, along with ways to make that energy more renewable.

## What's here now

- A map of data centers that are running, being built or planned, on top of each country's power grids
- A side-by-side list of data center rules in the US, UK and Australia
- Headlines about data center protests

## Run it locally

You need Python 3.10 or newer and Node.js 22.12 or newer.

Start Django:

```
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py load_seed
python manage.py runserver
```

In a second terminal, start Vite, which serves the React code and styles:

```
cd frontend
npm install
npm run dev
```

Then open http://127.0.0.1:8000. Keep both running. Django serves the pages, and changes to React or Sass files show up right away.

To try the built version instead, run `npm run build` in `frontend`, then start Django with `DJANGO_VITE_DEV=0 python manage.py runserver`.

## Deploy to Vercel

`vercel.json` sets up one Vercel project with two services:

| Path | Service |
| --- | --- |
| `/static/admin/` | `backend` (Django) |
| `/static/` | `frontend` (Vite) |
| Everything else, including `/api/` | `backend` (Django) |

Before the first deploy, set `DJANGO_SECRET_KEY` to a long random value in the Vercel project's environment variables, for both Production and Preview. The build fails without it.

The site's domain is `how-data-centers-work.site`. Add it to the Vercel project under Settings > Domains, then set the DNS records Vercel shows you. Django already accepts it, with or without `www`. To use another domain, list it in `DJANGO_ALLOWED_HOSTS`, with commas between names.

Each build makes a new SQLite database from the seed files. It is read-only once deployed, so the live site has no news or power lines and you can't sign in to `/admin`.

Django finds the built files through `backend/vite-manifest.json`. If you add an entry file or lazy-loaded code to the frontend, run `npm run manifest` in `frontend` and commit the result.

To run both services together with the [Vercel CLI](https://vercel.com/docs/cli) and [uv](https://docs.astral.sh/uv/), first do the Django setup above, then run this from the main folder with the virtual environment active:

```
DEV_ASSET_PORT=3000 vercel dev --local
```

## Update the data

`load_seed` fills in the data centers, grids and rules without going online. Power lines and news have to be downloaded. Run these in `backend` with the virtual environment active. None of them needs a key or an account.

| Command | What it does |
| --- | --- |
| `python manage.py sync_power_lines` | Downloads high-voltage lines. Add `US`, `UK` or `AU` to get just one country. |
| `python manage.py sync_news` | Adds protest headlines from the past month. Run it again whenever you want newer ones. |
| `python manage.py sync_data_centers` | Replaces the data centers with the latest release. |

The map and news services are free and shared, so they sometimes turn requests away. If a command fails, your existing data is kept and you can try again in a few minutes.

The rules are written by hand in `backend/atlas/seed/regulations.json`. Edit that file and run `load_seed` again. You can also browse everything at http://127.0.0.1:8000/admin after running `python manage.py createsuperuser`, but `load_seed` overwrites changes made there.

## How it fits together

Django renders the page: the header, the links and a place for React. React fills in the map, rules and news. The Sources page is all Django, with no React.

- `backend/atlas/models.py`: the database tables
- `backend/atlas/sources.py`: reads each outside data source
- `backend/atlas/management/commands/`: the commands above
- `backend/atlas/templates/atlas/`: the Django pages
- `backend/atlas/views.py`: the pages, and the JSON that React asks for under `/api/`
- `frontend/src/components/`: the React components
- `frontend/src/sass/`: the styles for both

### Styles

Django and React share one stylesheet, `sass/styles.scss`. The layout is adapted from [Organising styles for a React/Django hybrid](https://engineering.kraken.tech/news/2016/03/23/organising-styles-for-a-react-django-hybrid.html).

| Folder | What goes in it |
| --- | --- |
| `utils/` | Colors, sizes and mixins. Nothing here creates CSS by itself. |
| `base/` | Plain elements and text |
| `layout/` | Shared pieces such as buttons, tables and the page header |
| `components/` | One file per React component, with the same name |
| `pages/` | Styles for a single Django page |

When adding a component:

1. Give its Sass file the same name, and add it to `styles.scss`.
2. Start every class with the component's name, such as `.MapSection-panel`.
3. Don't nest selectors. Only the `narrow` mixin goes inside a rule.
4. Use shared classes such as `.note` and `.buttons` directly in the markup instead of copying them.

Run the tests with `python manage.py test` in `backend`.

## Data sources

See [DATA_SOURCES.md](DATA_SOURCES.md) for credits, licenses and what the data leaves out.

## Progress

- [x] Settle on the idea, the three countries and the stack
- [x] Create this repo
- [x] Set up the Django and React projects
- [x] Map data centers and power grids
- [ ] Show how energy flows from its source to a data center
- [ ] Add the section on making data centers greener
- [ ] Build the scroll-through explainer

## Thanks

Shout out to the Kraken engineering blog:

- [Organising styles for a React/Django hybrid](https://engineering.kraken.tech/news/2016/03/23/organising-styles-for-a-react-django-hybrid.html) shaped how Django and React share styles here.
- [Django, ELB health checks and continuous delivery](https://engineering.kraken.tech/news/2016/05/05/django-elb-health-checks.html) by David Winterbottom is a helpful read on deploying Django.
