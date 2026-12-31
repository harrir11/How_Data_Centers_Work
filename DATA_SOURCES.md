# Data sources

| What | Source | License |
| --- | --- | --- |
| Base map | [OpenFreeMap](https://openfreemap.org), © OpenMapTiles, data from OpenStreetMap | Free to use with credit |
| Data centers | [Data Center Atlas](https://github.com/kiankyars/datacenter-atlas) by Kian Kyars, December 9, 2026 snapshot | CC BY 4.0, with exceptions below |
| Grid areas | Built from [Natural Earth](https://www.naturalearthdata.com) borders | Public domain |
| US power lines | HIFLD, through Esri's ArcGIS service | US government data |
| UK and Australian power lines | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) | ODbL 1.0 |
| Protest news | [GDELT Project](https://www.gdeltproject.org) | Free to use with credit. Headlines belong to their publishers. |
| Rules | Written for this project. Each one links to its source. | |

## Data centers

`backend/atlas/seed/data_centers.json` keeps only the US, UK and Australian projects, groups their statuses into four and drops most columns.

Facts from third parties keep their own terms. Some locations come from OpenStreetMap and are covered by the [ODbL](https://opendatacommons.org/licenses/odbl/1-0/), © OpenStreetMap contributors. Some Australian locations come from Geoscience Australia (CC BY 4.0) and include G-NAF © Geoscape Australia. The atlas lists the terms for every source in its [license file](https://github.com/kiankyars/datacenter-atlas/blob/main/DATA_LICENSE.md).

One record, 330 East Cermak, uses City of Chicago data, which requires this notice:

> This site provides applications using data that has been modified for use from its original source, www.cityofchicago.org, the official website of the City of Chicago. The City of Chicago makes no claims as to the content, accuracy, timeliness, or completeness of any of the data provided at this site. The data provided at this site is subject to change at any time. It is understood that the data provided at this site is being used at one's own risk.

## What it leaves out

- The atlas is a sample of documented projects, not a full count. Don't use it to say how many data centers a country has.
- Most projects have no reported power figure. Those show as "Not reported" and are never estimated.
- Grid areas follow state and national borders. The real edges of the US grids cut through several states, including Texas. Alaska and Hawaii have their own separate grids, which are not drawn.
- The US power line data is several years old in places.
- GDELT finds articles by keyword, so some will be off topic. It records where the outlet is based, not where the protest was.
