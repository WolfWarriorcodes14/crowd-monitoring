import React, { useEffect, useRef } from 'react';
import h337 from 'heatmap.js';

const Heatmap = ({ video }) => {
    const containerRef = useRef(null);
    const heatmapRef = useRef(null);

    useEffect(() => {
        heatmapRef.current = h337.create({
            container: containerRef.current,
            radius: 30,
            gradient: {
                0.0: '#ffe5e5',   // light red
                0.3: '#ff9999',   // soft red
                0.5: '#ff4d4d',   // medium red
                0.7: '#e60000',   // strong red
                1.0: '#990000'    // deep red / maroon
            }
        });

        const fetchData = async () => {
            try {
                const res = await fetch(`/api/heatmap`);
                const data = await res.json();

                if (data && Array.isArray(data.data)) {
                    heatmapRef.current.setData(data);
                } else {
                    console.warn("📉 Heatmap data is malformed:", data);
                }
            } catch (err) {
                console.error('🔥 Error fetching heatmap data:', err);
            }
        };

        const interval = setInterval(fetchData, 500);
        return () => clearInterval(interval);
    }, [video]);

    return (
        <div
            ref={containerRef}
            style={{
                width: '800px',
                height: '600px',
                border: '1px solid #ccc',
                margin: 'auto',
            }}
        />
    );
};

export default Heatmap;


// import React, { useEffect, useRef } from 'react';
// import h337 from 'heatmap.js';

// const Heatmap = ({ video }) => {
//     const containerRef = useRef(null);
//     const heatmapRef = useRef(null);

//     useEffect(() => {
//         heatmapRef.current = h337.create({
//             container: containerRef.current,
//             radius: 30,
//         });

//         const fetchData = async () => {
//             try {
//                 const res = await fetch(`/api/heatmap`);
//                 const data = await res.json();

//                 if (data && Array.isArray(data.data)) {
//                     heatmapRef.current.setData(data);
//                 } else {
//                     console.warn("📉 Heatmap data is malformed:", data);
//                 }
//             } catch (err) {
//                 console.error('🔥 Error fetching heatmap data:', err);
//             }
//         };

//         const interval = setInterval(fetchData, 500);
//         return () => clearInterval(interval);
//     }, [video]);

//     return <div ref={containerRef} style={{
//         width: '800px',
//         height: '600px',
//         border: '1px solid #ccc',
//         margin: 'auto',
//     }} />;
// };

// export default Heatmap;
