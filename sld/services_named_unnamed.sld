<?xml version="1.0" encoding="UTF-8"?>
<!--
  Rule-based style for the "services" layer (healthcare places).
  RULE 1: places WITH a name     -> big green circle
  RULE 2: places WITHOUT a name  -> smaller orange circle (data-quality warning)
  Upload in GeoServer: Styles -> Add a new style -> upload this file,
  then Layers -> services -> Publishing -> Default style.
-->
<StyledLayerDescriptor version="1.0.0"
    xmlns="http://www.opengis.net/sld"
    xmlns:ogc="http://www.opengis.net/ogc"
    xmlns:xlink="http://www.w3.org/1999/xlink"
    xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
    xsi:schemaLocation="http://www.opengis.net/sld StyledLayerDescriptor.xsd">
  <NamedLayer>
    <Name>services</Name>
    <UserStyle>
      <Title>Healthcare: named vs unnamed</Title>
      <FeatureTypeStyle>

        <!-- RULE 1: has a name -->
        <Rule>
          <Name>named</Name>
          <Title>Named healthcare place</Title>
          <ogc:Filter>
            <ogc:Not>
              <ogc:PropertyIsNull>
                <ogc:PropertyName>name</ogc:PropertyName>
              </ogc:PropertyIsNull>
            </ogc:Not>
          </ogc:Filter>
          <PointSymbolizer>
            <Graphic>
              <Mark>
                <WellKnownName>circle</WellKnownName>
                <Fill><CssParameter name="fill">#1b7837</CssParameter></Fill>
                <Stroke><CssParameter name="stroke">#ffffff</CssParameter>
                        <CssParameter name="stroke-width">2</CssParameter></Stroke>
              </Mark>
              <Size>14</Size>
            </Graphic>
          </PointSymbolizer>
        </Rule>

        <!-- RULE 2: no name -->
        <Rule>
          <Name>unnamed</Name>
          <Title>Unnamed (check data)</Title>
          <ogc:Filter>
            <ogc:PropertyIsNull>
              <ogc:PropertyName>name</ogc:PropertyName>
            </ogc:PropertyIsNull>
          </ogc:Filter>
          <PointSymbolizer>
            <Graphic>
              <Mark>
                <WellKnownName>circle</WellKnownName>
                <Fill><CssParameter name="fill">#e66101</CssParameter></Fill>
                <Stroke><CssParameter name="stroke">#ffffff</CssParameter>
                        <CssParameter name="stroke-width">1</CssParameter></Stroke>
              </Mark>
              <Size>9</Size>
            </Graphic>
          </PointSymbolizer>
        </Rule>

      </FeatureTypeStyle>
    </UserStyle>
  </NamedLayer>
</StyledLayerDescriptor>
